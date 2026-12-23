import hmac
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile
from pydantic import ValidationError
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.ai.budget import (
    finalize_ai_usage,
    mark_ai_usage_unknown,
    reconcile_unknown_ai_usage,
    reserve_ai_usage,
)
from wanger_architect.ai.capabilities import (
    normalize_decision_weights,
    public_catalog,
    selected_model,
    settings_for_model,
)
from wanger_architect.ai.images import sanitize_architectural_image
from wanger_architect.ai.models import AIConversation, AIMessage, AIUsageReservation
from wanger_architect.ai.providers import AIProviderError, Completion, OpenAICompatibleProvider
from wanger_architect.ai.schemas import (
    AICompletionRequest,
    AICompletionResponse,
    AIConversationCreateRequest,
    AIConversationDetail,
    AIConversationListResponse,
    AIConversationMessageRequest,
    AIConversationSummary,
    AIConversationTurnResponse,
    AIDesignBriefRequest,
    AIDesignBriefResponse,
    AIDesignDecisionRequest,
    AIDesignDecisionResponse,
    AIStoredMessage,
    AIUnknownUsageItem,
    AIUnknownUsageListResponse,
    AIUsageReconciliationRequest,
    AIUsageReconciliationResponse,
    AIUsageResponse,
)
from wanger_architect.core.config import Settings, get_settings
from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.redis import consume_rate_limit
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User
from wanger_architect.subscriptions.service import effective_plan_for_user

router = APIRouter(prefix="/ai", tags=["ai"])
DISCLAIMER = (
    "AI-generated information is preliminary and educational. It is not a certified "
    "architectural or engineering design, structural-safety assessment, "
    "or code-compliance approval."
)


MAX_CONTEXT_MESSAGES = 20
MAX_CONTEXT_CHARACTERS = 20_000
MAX_CONVERSATION_MESSAGES = 100


async def _check_ai_request(user: User, session: AsyncSession, settings: Settings) -> None:
    if not settings.ai_enabled:
        raise ApplicationError(
            "ai_unavailable",
            "AI assistance is not configured. Other Wanger Architect tools remain available.",
            503,
        )
    plan = await effective_plan_for_user(session, user.id, settings)
    request_limit = min(settings.ai_requests_per_minute, plan.requests_per_minute)
    try:
        allowed = await consume_rate_limit(
            f"ai:completion:{user.id}",
            request_limit,
            60,
        )
    except Exception as exc:
        raise ApplicationError(
            "ai_temporarily_unavailable", "AI service is temporarily unavailable", 503
        ) from exc
    if not allowed:
        raise ApplicationError(
            "ai_rate_limit_exceeded", "Too many AI requests. Try again later.", 429
        )


async def _run_completion(
    user: User,
    session: AsyncSession,
    prompt: str,
    history: list[dict[str, str]],
    settings: Settings,
    *,
    reservation_id: UUID | None = None,
    commit: bool = True,
    model_id: str | None = None,
) -> tuple[Completion, Decimal | None]:
    plan = await effective_plan_for_user(session, user.id, settings)
    model = selected_model(settings, model_id)
    billing_settings = settings_for_model(settings, model)
    if reservation_id is None:
        budget_text = "\n".join([*(item["content"] for item in history), prompt])
        reservation_id = await reserve_ai_usage(
            session, user.id, budget_text, billing_settings,
            provider_id=settings.ai_provider, model_id=model
        )
    provider = OpenAICompatibleProvider(settings)
    try:
        completion = await provider.complete(
            prompt,
            min(settings.ai_max_output_tokens, plan.max_output_tokens),
            history=history,
            model_id=model,
        )
    except AIProviderError as exc:
        await mark_ai_usage_unknown(session, reservation_id)
        raise ApplicationError(
            "ai_provider_unavailable", "AI provider could not complete the request", 502
        ) from exc
    actual_cost = await finalize_ai_usage(
        session,
        reservation_id,
        completion.input_tokens,
        completion.output_tokens,
    )
    if commit:
        await session.commit()
    return completion, actual_cost


async def _release_unused_ai_reservation(
    session: AsyncSession, reservation_id: UUID
) -> None:
    await finalize_ai_usage(session, reservation_id, 0, 0)
    await session.commit()


def _stored_message(message: AIMessage) -> AIStoredMessage:
    return AIStoredMessage.model_validate(message, from_attributes=True)


def _conversation_summary(conversation: AIConversation) -> AIConversationSummary:
    return AIConversationSummary.model_validate(conversation, from_attributes=True)


async def _owned_conversation(
    session: AsyncSession, user: User, conversation_id: UUID
) -> AIConversation:
    conversation = await session.scalar(
        select(AIConversation).where(
            AIConversation.id == conversation_id,
            AIConversation.user_id == user.id,
            AIConversation.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if conversation is None:
        raise ApplicationError("ai_conversation_not_found", "Conversation not found", 404)
    return conversation


async def _purge_expired_conversations(session: AsyncSession, user: User) -> None:
    await session.execute(
        delete(AIConversation).where(
            AIConversation.user_id == user.id,
            AIConversation.expires_at <= datetime.now(UTC),
        )
    )
    await session.flush()


def _bounded_context(messages: list[AIMessage]) -> list[dict[str, str]]:
    selected: list[dict[str, str]] = []
    used = 0
    for message in reversed(messages):
        remaining = MAX_CONTEXT_CHARACTERS - used
        if remaining <= 0 or len(selected) >= MAX_CONTEXT_MESSAGES:
            break
        content = message.content[-remaining:]
        selected.append({"role": message.role, "content": content})
        used += len(content)
    return list(reversed(selected))


async def _purge_all_expired_conversations(
    session: AsyncSession, actor_user_id: UUID | None
) -> int:
    result = await session.execute(
        delete(AIConversation)
        .where(AIConversation.expires_at <= datetime.now(UTC))
        .returning(AIConversation.id)
    )
    deleted_count = len(result.scalars().all())
    session.add(
        AuditEvent(
            actor_user_id=actor_user_id,
            target_user_id=None,
            event_type="ai.expired_conversations_purged",
            metadata_json={"deleted_count": deleted_count},
        )
    )
    await session.commit()
    return deleted_count


def _require_maintenance_key(settings: Settings, supplied_key: str | None) -> None:
    expected_key = settings.ai_maintenance_token.get_secret_value()
    if (
        len(expected_key) < 32
        or not supplied_key
        or not hmac.compare_digest(supplied_key, expected_key)
    ):
        raise ApplicationError(
            "ai_maintenance_unauthorized",
            "A valid AI maintenance credential is required.",
            403,
        )


async def _require_external_consent(consent: bool) -> None:
    if not consent:
        raise ApplicationError(
            "ai_consent_required",
            "Explicit consent is required before sending text to an external AI provider",
            400,
        )


@router.get("/catalog")
async def get_ai_catalog(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    settings = get_settings()
    plan = await effective_plan_for_user(session, user.id, settings)
    now = datetime.now(UTC)
    period_start = now.date().replace(day=1)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    monthly_requests = await session.scalar(
        select(func.count()).select_from(AIUsageReservation).where(
            AIUsageReservation.user_id == user.id,
            AIUsageReservation.period_start == period_start,
        )
    )
    daily_requests = await session.scalar(
        select(func.count()).select_from(AIUsageReservation).where(
            AIUsageReservation.user_id == user.id,
            AIUsageReservation.created_at >= day_start,
        )
    )
    monthly_tokens = await session.scalar(
        select(func.coalesce(func.sum(AIUsageReservation.reserved_tokens), 0)).where(
            AIUsageReservation.user_id == user.id,
            AIUsageReservation.period_start == period_start,
        )
    )
    daily_tokens = await session.scalar(
        select(func.coalesce(func.sum(AIUsageReservation.reserved_tokens), 0)).where(
            AIUsageReservation.user_id == user.id,
            AIUsageReservation.created_at >= day_start,
        )
    )
    daily_spend = await session.scalar(
        select(func.coalesce(func.sum(func.greatest(
            AIUsageReservation.reserved_cost_usd,
            func.coalesce(AIUsageReservation.actual_cost_usd, 0),
        )), 0)).where(
            AIUsageReservation.user_id == user.id,
            AIUsageReservation.created_at >= day_start,
        )
    )
    monthly_spend = await session.scalar(
        select(func.coalesce(func.sum(func.greatest(
            AIUsageReservation.reserved_cost_usd,
            func.coalesce(AIUsageReservation.actual_cost_usd, 0),
        )), 0)).where(
            AIUsageReservation.user_id == user.id,
            AIUsageReservation.period_start == period_start,
        )
    )
    return {
        **public_catalog(settings),
        "current_plan": {
            "id": plan.key,
            "monthly_requests": plan.monthly_requests,
            "monthly_spend_usd": str(plan.monthly_spend_usd),
            "requests_per_minute": plan.requests_per_minute,
            "daily_requests": plan.daily_requests,
            "daily_tokens": plan.daily_tokens,
            "daily_spend_usd": str(plan.daily_spend_usd),
            "monthly_tokens": plan.monthly_tokens,
            "max_image_bytes": plan.max_image_bytes,
            "max_output_tokens": plan.max_output_tokens,
        },
        "usage": {
            "daily_requests": int(daily_requests or 0),
            "daily_tokens": int(daily_tokens or 0),
            "daily_spend_usd": str(daily_spend or 0),
            "monthly_requests": int(monthly_requests or 0),
            "monthly_tokens": int(monthly_tokens or 0),
            "monthly_spend_usd": str(monthly_spend or 0),
        },
    }


@router.post("/completions", response_model=AICompletionResponse)
async def create_completion(
    payload: AICompletionRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AICompletionResponse:
    settings = get_settings()
    await _require_external_consent(payload.consent_to_external_processing)
    await _check_ai_request(user, session, settings)
    completion, actual_cost = await _run_completion(
        user, session, payload.prompt, [], settings, model_id=payload.model_id
    )
    return AICompletionResponse(
        answer=completion.text,
        provider=completion.provider,
        model=completion.model,
        usage=AIUsageResponse(
            input_tokens=completion.input_tokens,
            output_tokens=completion.output_tokens,
            estimated_cost_usd=float(actual_cost) if actual_cost is not None else None,
        ),
        disclaimer=DISCLAIMER,
    )




@router.get("/conversations", response_model=AIConversationListResponse)
async def list_conversations(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIConversationListResponse:
    await _purge_expired_conversations(session, user)
    rows = await session.scalars(
        select(AIConversation)
        .where(
            AIConversation.user_id == user.id,
            AIConversation.expires_at > datetime.now(UTC),
        )
        .order_by(desc(AIConversation.updated_at), desc(AIConversation.id))
        .limit(50)
    )
    conversations = list(rows)
    await session.commit()
    settings = get_settings()
    return AIConversationListResponse(
        items=[_conversation_summary(row) for row in conversations],
        retention_days=settings.ai_conversation_retention_days,
    )


@router.post("/conversations", response_model=AIConversationTurnResponse, status_code=201)
async def create_conversation(
    payload: AIConversationCreateRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIConversationTurnResponse:
    await _require_external_consent(payload.consent_to_external_processing)
    if not payload.save_history:
        raise ApplicationError(
            "ai_history_consent_required",
            "Explicit consent is required to save this conversation.",
            400,
        )
    settings = get_settings()
    await _check_ai_request(user, session, settings)
    model = selected_model(settings, payload.model_id)
    billing_settings = settings_for_model(settings, model)
    await _purge_expired_conversations(session, user)
    reservation_id = await reserve_ai_usage(
        session, user.id, payload.prompt, billing_settings,
        provider_id=settings.ai_provider, model_id=model
    )
    now = datetime.now(UTC)
    conversation = AIConversation(
        user_id=user.id,
        title=payload.prompt.strip().replace("\n", " ")[:120],
        created_at=now,
        updated_at=now,
        expires_at=now + timedelta(days=settings.ai_conversation_retention_days),
    )
    session.add(conversation)
    await session.flush()
    user_message = AIMessage(
        conversation_id=conversation.id, role="user", content=payload.prompt
    )
    session.add(user_message)
    await session.flush()
    completion, actual_cost = await _run_completion(
        user, session, payload.prompt, [], settings, reservation_id=reservation_id,
        commit=False, model_id=payload.model_id
    )
    assistant_message = AIMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=completion.text,
        provider=completion.provider,
        model=completion.model,
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
    )
    session.add(assistant_message)
    conversation.updated_at = datetime.now(UTC)
    conversation.expires_at = datetime.now(UTC) + timedelta(
        days=settings.ai_conversation_retention_days
    )
    await session.commit()
    await session.refresh(user_message)
    await session.refresh(assistant_message)
    return AIConversationTurnResponse(
        conversation_id=conversation.id,
        title=conversation.title,
        user_message=_stored_message(user_message),
        assistant_message=_stored_message(assistant_message),
        usage=AIUsageResponse(
            input_tokens=completion.input_tokens,
            output_tokens=completion.output_tokens,
            estimated_cost_usd=float(actual_cost) if actual_cost is not None else None,
        ),
        disclaimer=DISCLAIMER,
        expires_at=conversation.expires_at,
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=AIConversationTurnResponse,
)
async def add_conversation_message(
    conversation_id: UUID,
    payload: AIConversationMessageRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIConversationTurnResponse:
    await _require_external_consent(payload.consent_to_external_processing)
    settings = get_settings()
    await _check_ai_request(user, session, settings)
    model = selected_model(settings, payload.model_id)
    billing_settings = settings_for_model(settings, model)
    await _purge_expired_conversations(session, user)
    conversation = await _owned_conversation(session, user, conversation_id)
    rows = await session.scalars(
        select(AIMessage)
        .where(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at, AIMessage.id)
    )
    messages = list(rows)
    if len(messages) + 2 > MAX_CONVERSATION_MESSAGES:
        raise ApplicationError(
            "ai_conversation_limit_reached",
            "This conversation reached its message limit. Start a new conversation.",
            409,
        )
    history = _bounded_context(messages)
    original_snapshot = [(item.id, item.role, item.content) for item in messages]
    budget_text = "\n".join([*(item["content"] for item in history), payload.prompt])
    # Reservation commits its transaction. Reacquire the row lock and verify
    # the context did not change while the reservation was being committed.
    reservation_id = await reserve_ai_usage(
        session, user.id, budget_text, billing_settings,
        provider_id=settings.ai_provider, model_id=model
    )
    conversation = await _owned_conversation(session, user, conversation_id)
    rows = await session.scalars(
        select(AIMessage)
        .where(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at, AIMessage.id)
    )
    current_messages = list(rows)
    current_snapshot = [
        (item.id, item.role, item.content) for item in current_messages
    ]
    if current_snapshot != original_snapshot:
        await _release_unused_ai_reservation(session, reservation_id)
        raise ApplicationError(
            "ai_conversation_changed",
            "This conversation changed in another request. Retry your message.",
            409,
        )
    messages = current_messages
    history = _bounded_context(messages)
    user_message = AIMessage(
        conversation_id=conversation.id, role="user", content=payload.prompt
    )
    session.add(user_message)
    await session.flush()
    completion, actual_cost = await _run_completion(
        user,
        session,
        payload.prompt,
        history,
        settings,
        reservation_id=reservation_id,
        commit=False,
        model_id=payload.model_id,
    )
    assistant_message = AIMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=completion.text,
        provider=completion.provider,
        model=completion.model,
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
    )
    session.add(assistant_message)
    conversation.updated_at = datetime.now(UTC)
    conversation.expires_at = datetime.now(UTC) + timedelta(
        days=settings.ai_conversation_retention_days
    )
    await session.commit()
    await session.refresh(user_message)
    await session.refresh(assistant_message)
    return AIConversationTurnResponse(
        conversation_id=conversation.id,
        title=conversation.title,
        user_message=_stored_message(user_message),
        assistant_message=_stored_message(assistant_message),
        usage=AIUsageResponse(
            input_tokens=completion.input_tokens,
            output_tokens=completion.output_tokens,
            estimated_cost_usd=float(actual_cost) if actual_cost is not None else None,
        ),
        disclaimer=DISCLAIMER,
        expires_at=conversation.expires_at,
    )


@router.get("/conversations/{conversation_id}", response_model=AIConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIConversationDetail:
    await _purge_expired_conversations(session, user)
    conversation = await _owned_conversation(session, user, conversation_id)
    rows = await session.scalars(
        select(AIMessage)
        .where(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at, AIMessage.id)
        .limit(MAX_CONVERSATION_MESSAGES)
    )
    messages = list(rows)
    await session.commit()
    return AIConversationDetail(
        **_conversation_summary(conversation).model_dump(),
        messages=[_stored_message(message) for message in messages],
    )


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    conversation = await session.scalar(
        select(AIConversation).where(
            AIConversation.id == conversation_id,
            AIConversation.user_id == user.id,
        ).with_for_update()
    )
    if conversation is None:
        raise ApplicationError("ai_conversation_not_found", "Conversation not found", 404)
    await session.delete(conversation)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="ai.conversation_deleted",
            metadata_json={},
        )
    )
    await session.commit()




def _parse_ai_json(text: str) -> dict[str, object]:
    value = text.strip()
    fence = chr(96) * 3
    if value.startswith(fence):
        value = value.removeprefix(fence + "json").removeprefix(fence).strip()
        if value.endswith(fence):
            value = value[:-3].strip()
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ApplicationError(
            "ai_structured_output_invalid",
            "The AI provider returned an invalid structured result. Please retry.",
            502,
        ) from exc
    if not isinstance(parsed, dict):
        raise ApplicationError(
            "ai_structured_output_invalid",
            "The AI provider returned an invalid structured result.",
            502,
        )
    return parsed


@router.post("/design-brief", response_model=AIDesignBriefResponse)
async def create_design_brief(
    payload: AIDesignBriefRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIDesignBriefResponse:
    settings = get_settings()
    await _require_external_consent(payload.consent_to_external_processing)
    await _check_ai_request(user, session, settings)
    language = payload.language
    if language == "auto":
        language = "fa" if any("\u0600" <= char <= "\u06ff" for char in payload.goals) else "en"
    source = payload.model_dump(exclude={"consent_to_external_processing", "model_id"})
    prompt = (
        "Create a preliminary architectural Design Brief from the supplied facts. "
        "Return ONLY valid JSON matching this schema: "
        '{"project_intent":"string","users":["string"],'
        '"spaces":[{"name":"string","purpose":"string"}],'
        '"area_schedule":[{"space":"string","area":"string"}],"site_and_context":["string"],'
        '"functional_relationships":["string"],"aesthetic_direction":["string"],'
        '"constraints":["string"],'
        '"assumptions":["string"],"open_questions":["string"],'
        '"risks":["string"],"language":"fa|en"}. '
        "Do not invent area values, site facts, regulations, costs, or user requirements. "
        "Represent missing data as open questions and assumptions explicitly. "
        f"Write all user-facing values in {language}. "
        f"Input facts: {json.dumps(source, ensure_ascii=False)}"
    )
    completion, actual_cost = await _run_completion(
        user, session, prompt, [], settings, model_id=payload.model_id
    )
    result = _parse_ai_json(completion.text)
    result["language"] = language
    result["disclaimer"] = DISCLAIMER
    result["usage"] = {
        "input_tokens": completion.input_tokens,
        "output_tokens": completion.output_tokens,
        "estimated_cost_usd": float(actual_cost) if actual_cost is not None else None,
    }
    try:
        return AIDesignBriefResponse.model_validate(result)
    except ValidationError as exc:
        raise ApplicationError(
            "ai_design_brief_invalid", "AI returned an incomplete Design Brief. Please retry.", 502
        ) from exc


@router.post("/design-decisions", response_model=AIDesignDecisionResponse)
async def compare_design_decisions(
    payload: AIDesignDecisionRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIDesignDecisionResponse:
    settings = get_settings()
    await _require_external_consent(payload.consent_to_external_processing)
    await _check_ai_request(user, session, settings)
    invalid_options = len(set(payload.options)) != len(payload.options) or any(
        not item.strip() for item in payload.options
    )
    if invalid_options:
        raise ApplicationError(
            "ai_decision_options_invalid", "Options must be unique and non-empty.", 422
        )
    normalized_weights = normalize_decision_weights(
        payload.criteria, payload.criterion_weights
    )
    language = payload.language
    if language == "auto":
        language = (
            "fa"
            if any("\u0600" <= char <= "\u06ff" for char in payload.design_question)
            else "en"
        )
    source = payload.model_dump(exclude={"consent_to_external_processing", "model_id"})
    source["criterion_weights"] = normalized_weights
    prompt = (
        "Compare the supplied architectural design options transparently. Return ONLY valid JSON "
        "matching: {'decision_question':'string',"
        "'criteria':[{'name':'string','weight':0.0,'basis':'string'}],"
        "'options':[{'name':'string','strengths':['string'],"
        "'weaknesses':['string'],'scores':[{'criterion':'string',"
        "'score':0.0,'evidence':'string'}]}],'trade_offs':['string'],'missing_evidence':['string'],"
        "'sensitivity_notes':['string'],'recommendation':'string',"
        "'caveats':['string'],'language':'fa|en'}. "
        "Scores are comparative and provisional, never objective facts. "
        "Do not invent evidence, prices, "
        "regulations, site conditions, or measurements. If evidence is absent, "
        "mark it unknown and lower "
        "confidence. Reflect the supplied weights without silently changing them. "
        f"Write user-facing values in {language}. Input: {json.dumps(source, ensure_ascii=False)}"
    )
    completion, actual_cost = await _run_completion(
        user, session, prompt, [], settings, model_id=payload.model_id
    )
    result = _parse_ai_json(completion.text)
    raw_criteria = result.get("criteria")
    if not isinstance(raw_criteria, list):
        raise ApplicationError("ai_decision_result_invalid", "AI returned invalid criteria.", 502)
    basis_by_name = {
        item.get("name"): item.get("basis", "Weight supplied by the user.")
        for item in raw_criteria
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    result["criteria"] = [
        {
            "name": criterion,
            "weight": normalized_weights[criterion],
            "basis": basis_by_name.get(criterion, "Weight supplied by the user."),
        }
        for criterion in payload.criteria
    ]
    raw_options = result.get("options")
    if not isinstance(raw_options, list) or {
        item.get("name") for item in raw_options
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    } != set(payload.options):
        raise ApplicationError(
            "ai_decision_result_invalid",
            "AI result did not preserve the supplied design options.",
            502,
        )
    for option in raw_options:
        if not isinstance(option, dict) or not isinstance(option.get("scores"), list):
            raise ApplicationError(
                "ai_decision_result_invalid", "AI returned invalid option scores.", 502
            )
        if {
            score.get("criterion")
            for score in option["scores"]
            if isinstance(score, dict) and isinstance(score.get("criterion"), str)
        } != set(payload.criteria):
            raise ApplicationError(
                "ai_decision_result_invalid",
                "AI result did not score every supplied criterion.",
                502,
            )
    result["language"] = language
    result["disclaimer"] = DISCLAIMER
    result["usage"] = {
        "input_tokens": completion.input_tokens,
        "output_tokens": completion.output_tokens,
        "estimated_cost_usd": float(actual_cost) if actual_cost is not None else None,
    }
    try:
        return AIDesignDecisionResponse.model_validate(result)
    except ValidationError as exc:
        raise ApplicationError(
            "ai_decision_result_invalid",
            "AI returned an incomplete design comparison. Please retry.",
            502,
        ) from exc


@router.post("/images/analyze")
async def analyze_architectural_image(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    image: Annotated[UploadFile, File()],
    prompt: str = Form(
        default=(
            "Describe the visible architectural elements, spatial organization, materials "
            "that can be visually identified, lighting, and uncertainties."
        ),
        max_length=3000,
    ),
    consent_to_external_processing: bool = Form(default=False),
    model_id: str | None = Form(default=None),
    language: str = Form(default="auto"),
) -> dict[str, object]:
    settings = get_settings()
    await _require_external_consent(consent_to_external_processing)
    await _check_ai_request(user, session, settings)
    plan = await effective_plan_for_user(session, user.id, settings)
    model = selected_model(settings, model_id, vision=True)
    if language not in {"auto", "fa", "en"}:
        raise ApplicationError("ai_language_invalid", "Language must be auto, fa, or en.", 422)
    if not prompt.strip():
        raise ApplicationError(
            "ai_image_prompt_empty", "Image analysis prompt cannot be empty.", 422
        )
    if language == "auto":
        language = "fa" if any("\u0600" <= char <= "\u06ff" for char in prompt) else "en"
    localized_prompt = f"Answer in {language}. {prompt}"
    raw = await image.read(plan.max_image_bytes + 1)
    if len(raw) > plan.max_image_bytes:
        raise ApplicationError("ai_image_too_large", "Image exceeds your plan's upload limit.", 413)
    image_bytes = sanitize_architectural_image(raw)
    if len(image_bytes) > plan.max_image_bytes:
        raise ApplicationError(
            "ai_image_too_large", "Normalized image exceeds your plan upload limit.", 413
        )
    billing_settings = settings_for_model(settings, model)
    reservation_id = await reserve_ai_usage(
        session, user.id, localized_prompt + (" " + ("x" * 1000)), billing_settings,
        provider_id=settings.ai_provider, model_id=model
    )
    provider = OpenAICompatibleProvider(settings)
    try:
        completion = await provider.analyze_image(
            localized_prompt,
            image_bytes,
            "image/jpeg",
            min(settings.ai_max_output_tokens, plan.max_output_tokens),
            model,
        )
    except AIProviderError as exc:
        await mark_ai_usage_unknown(session, reservation_id)
        raise ApplicationError(
            "ai_provider_unavailable", "AI vision provider could not complete the request.", 502
        ) from exc
    actual_cost = await finalize_ai_usage(
        session, reservation_id, completion.input_tokens, completion.output_tokens
    )
    await session.commit()
    return {
        "analysis": completion.text,
        "provider": completion.provider,
        "model": completion.model,
        "usage": {
            "input_tokens": completion.input_tokens,
            "output_tokens": completion.output_tokens,
            "estimated_cost_usd": float(actual_cost) if actual_cost is not None else None,
        },
        "image_persisted": False,
        "metadata_stripped": True,
        "disclaimer": DISCLAIMER,
    }


@router.post("/maintenance/conversations/expired", response_model=dict[str, int])
async def purge_expired_ai_conversations_scheduled(
    session: Annotated[AsyncSession, Depends(get_session)],
    maintenance_key: Annotated[
        str | None, Header(alias="X-Wanger-AI-Maintenance-Key")
    ] = None,
) -> dict[str, int]:
    _require_maintenance_key(get_settings(), maintenance_key)
    deleted_count = await _purge_all_expired_conversations(session, None)
    return {"deleted_count": deleted_count}


@router.delete("/admin/conversations/expired", response_model=dict[str, int])
async def purge_expired_ai_conversations(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, int]:
    require_ai_admin(user)
    deleted_count = await _purge_all_expired_conversations(session, user.id)
    return {"deleted_count": deleted_count}


@router.delete("/conversations", status_code=204)
async def delete_all_conversations(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    result = await session.execute(
        delete(AIConversation)
        .where(AIConversation.user_id == user.id)
        .returning(AIConversation.id)
    )
    deleted_count = len(result.scalars().all())
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="ai.conversations_deleted",
            metadata_json={"deleted_count": deleted_count},
        )
    )
    await session.commit()


def require_ai_admin(user: User) -> None:
    if user.status != "active" or user.role != "admin":
        raise ApplicationError("admin_required", "Administrator access is required", 403)


@router.get("/admin/usage/unknown", response_model=AIUnknownUsageListResponse)
async def list_unknown_ai_usage(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> AIUnknownUsageListResponse:
    require_ai_admin(user)
    rows = await session.scalars(
        select(AIUsageReservation)
        .where(AIUsageReservation.status == "unknown")
        .order_by(desc(AIUsageReservation.created_at), desc(AIUsageReservation.id))
        .limit(limit)
        .offset(offset)
    )
    items = [
        AIUnknownUsageItem(
            id=row.id,
            user_id=row.user_id,
            provider_id=row.provider_id,
            model_id=row.model_id,
            period_start=row.period_start,
            reserved_cost_usd=str(row.reserved_cost_usd),
            created_at=row.created_at,
        )
        for row in rows
    ]
    return AIUnknownUsageListResponse(items=items, limit=limit, offset=offset)


@router.post(
    "/admin/usage/{reservation_id}/reconcile",
    response_model=AIUsageReconciliationResponse,
)
async def reconcile_unknown_usage(
    reservation_id: UUID,
    payload: AIUsageReconciliationRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIUsageReconciliationResponse:
    require_ai_admin(user)
    actual = await reconcile_unknown_ai_usage(
        session,
        reservation_id,
        payload.input_tokens,
        payload.output_tokens,
    )
    reconciled_reservation = await session.get(AIUsageReservation, reservation_id)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=(
                reconciled_reservation.user_id if reconciled_reservation is not None else None
            ),
            event_type="ai.usage_reconciled",
            metadata_json={
                "reservation_id": str(reservation_id),
                "input_tokens": payload.input_tokens,
                "output_tokens": payload.output_tokens,
                "actual_cost_usd": str(actual),
                "evidence_reference": payload.evidence_reference,
            },
        )
    )
    await session.commit()
    return AIUsageReconciliationResponse(
        id=reservation_id,
        status="completed",
        input_tokens=payload.input_tokens,
        output_tokens=payload.output_tokens,
        actual_cost_usd=str(actual),
    )
