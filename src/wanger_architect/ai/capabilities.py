from __future__ import annotations

import json
import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from uuid import UUID

from wanger_architect.core.config import Settings
from wanger_architect.core.errors import ApplicationError


@dataclass(frozen=True)
class Plan:
    key: str
    monthly_requests: int
    monthly_spend_usd: Decimal
    requests_per_minute: int
    daily_requests: int
    daily_tokens: int
    daily_spend_usd: Decimal
    monthly_tokens: int
    max_image_bytes: int
    max_output_tokens: int


PLANS: dict[str, Plan] = {
    "free": Plan(
        "free", 30, Decimal("0.25"), 5, 5, 10_000, Decimal("0.05"),
        50_000, 4 * 1024 * 1024, 512,
    ),
    "student": Plan(
        "student", 150, Decimal("2.00"), 10, 20, 50_000, Decimal("0.50"),
        250_000, 8 * 1024 * 1024, 1024,
    ),
    "professional": Plan(
        "professional", 1000, Decimal("20.00"), 20, 100, 500_000, Decimal("5.00"),
        2_000_000, 12 * 1024 * 1024, 2048,
    ),
    "studio": Plan(
        "studio", 5000, Decimal("100.00"), 30, 300, 2_000_000, Decimal("25.00"),
        10_000_000, 16 * 1024 * 1024, 4096,
    ),
}


def configured_models(settings: Settings) -> list[str]:
    configured = [
        item.strip() for item in settings.ai_model_allowlist.split(",") if item.strip()
    ]
    if settings.ai_model and settings.ai_model not in configured:
        configured.insert(0, settings.ai_model)
    return list(dict.fromkeys(configured))


def vision_models(settings: Settings) -> set[str]:
    allowed = set(configured_models(settings))
    requested = {
        item.strip() for item in settings.ai_vision_models.split(",") if item.strip()
    }
    return allowed.intersection(requested)


def selected_model(settings: Settings, requested: str | None, *, vision: bool = False) -> str:
    available = vision_models(settings) if vision else set(configured_models(settings))
    model = requested or settings.ai_model
    if not model or model not in available:
        code = "ai_vision_model_unavailable" if vision else "ai_model_unavailable"
        message = (
            "No configured vision-capable model is available."
            if vision
            else "The selected AI model is not enabled by the server."
        )
        raise ApplicationError(code, message, 422)
    return model


def plan_for_user(user_id: UUID, settings: Settings) -> Plan:
    try:
        overrides = json.loads(settings.ai_plan_overrides_json or "{}")
    except json.JSONDecodeError as exc:
        raise ApplicationError(
            "ai_plan_configuration_invalid",
            "AI plan configuration is invalid.",
            503,
        ) from exc
    if not isinstance(overrides, dict):
        raise ApplicationError(
            "ai_plan_configuration_invalid",
            "AI plan configuration is invalid.",
            503,
        )
    plan_key = overrides.get(str(user_id), "free")
    if not isinstance(plan_key, str) or plan_key not in PLANS:
        raise ApplicationError(
            "ai_plan_configuration_invalid",
            "AI plan assignment is invalid.",
            503,
        )
    return PLANS[plan_key]


def normalize_decision_weights(
    criteria: list[str], weights: dict[str, float]
) -> dict[str, float]:
    invalid_criteria = (
        not criteria
        or len(set(criteria)) != len(criteria)
        or any(not item.strip() for item in criteria)
    )
    if invalid_criteria:
        raise ApplicationError(
            "ai_decision_criteria_invalid",
            "Criteria must be unique and non-empty.",
            422,
        )
    if set(weights) - set(criteria):
        raise ApplicationError(
            "ai_decision_weights_invalid",
            "Weights may only reference listed criteria.",
            422,
        )
    invalid_weights = any(
        not math.isfinite(weight) or not 0 <= weight <= 100
        for weight in weights.values()
    )
    if invalid_weights:
        raise ApplicationError(
            "ai_decision_weights_invalid",
            "Criterion weights must be finite values between 0 and 100.",
            422,
        )
    total = sum(weights.values())
    if weights and total <= 0:
        raise ApplicationError(
            "ai_decision_weights_invalid",
            "At least one criterion weight must be positive.",
            422,
        )
    if not weights:
        value = round(100 / len(criteria), 2)
        normalized = {criterion: value for criterion in criteria}
        drift = round(100 - sum(normalized.values()), 2)
        normalized[criteria[0]] = round(normalized[criteria[0]] + drift, 2)
        return normalized
    normalized = {
        criterion: round(weights.get(criterion, 0) * 100 / total, 2)
        for criterion in criteria
    }
    # Correct rounding drift so the displayed weights sum to exactly 100.
    drift = round(100 - sum(normalized.values()), 2)
    normalized[criteria[0]] = round(normalized[criteria[0]] + drift, 2)
    return normalized


def settings_for_model(settings: Settings, model_id: str) -> Settings:
    try:
        pricing = json.loads(settings.ai_model_pricing_json or "{}")
    except json.JSONDecodeError as exc:
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing configuration is invalid.",
            503,
        ) from exc
    if not isinstance(pricing, dict):
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing configuration is invalid.",
            503,
        )
    model_prices = pricing.get(model_id)
    if model_prices is None:
        return settings
    if not isinstance(model_prices, dict):
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing configuration is invalid.",
            503,
        )
    try:
        input_price = Decimal(str(model_prices["input_price_per_million"]))
        output_price = Decimal(str(model_prices["output_price_per_million"]))
    except (KeyError, ValueError, TypeError, InvalidOperation) as exc:
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing configuration is invalid.",
            503,
        ) from exc
    invalid_price = (
        not input_price.is_finite()
        or not output_price.is_finite()
        or input_price < 0
        or output_price < 0
    )
    if invalid_price:
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing must be finite and non-negative.",
            503,
        )
    return settings.model_copy(
        update={
            "ai_input_price_per_million": input_price,
            "ai_output_price_per_million": output_price,
        }
    )


def public_catalog(settings: Settings) -> dict[str, object]:
    models = configured_models(settings)
    vision = vision_models(settings)
    try:
        pricing = json.loads(settings.ai_model_pricing_json or "{}")
    except json.JSONDecodeError as exc:
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing configuration is invalid.",
            503,
        ) from exc
    if not isinstance(pricing, dict):
        raise ApplicationError(
            "ai_pricing_configuration_invalid",
            "AI model pricing configuration is invalid.",
            503,
        )
    model_items = []
    for model in models:
        model_settings = settings_for_model(settings, model)
        model_items.append(
            {
                "id": model,
                "vision": model in vision,
                "default": model == settings.ai_model,
                "input_price_per_million": str(
                    model_settings.ai_input_price_per_million
                ),
                "output_price_per_million": str(
                    model_settings.ai_output_price_per_million
                ),
            }
        )
    return {
        "enabled": settings.ai_enabled and bool(models),
        "provider": settings.ai_provider,
        "models": model_items,
        "plans": [
            {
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
            }
            for plan in PLANS.values()
        ],
    }
