from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AICompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=8000)
    consent_to_external_processing: bool
    model_id: str | None = Field(default=None, min_length=1, max_length=120)


class AIUsageResponse(BaseModel):
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost_usd: float | None


class AICompletionResponse(BaseModel):
    answer: str
    provider: str
    model: str
    usage: AIUsageResponse
    disclaimer: str


class AIUnknownUsageItem(BaseModel):
    provider_id: str
    model_id: str
    id: UUID
    user_id: UUID | None
    period_start: date
    reserved_cost_usd: str
    created_at: datetime


class AIUnknownUsageListResponse(BaseModel):
    items: list[AIUnknownUsageItem]
    limit: int
    offset: int


class AIUsageReconciliationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Copy token counts from the provider's usage/billing record after review.
    input_tokens: int = Field(strict=True, ge=0, le=2_000_000)
    output_tokens: int = Field(strict=True, ge=0, le=2_000_000)
    evidence_reference: str = Field(
        min_length=3, max_length=160, pattern=r"^[A-Za-z0-9._:/-]+$"
    )


class AIUsageReconciliationResponse(BaseModel):
    id: UUID
    status: str
    input_tokens: int
    output_tokens: int
    actual_cost_usd: str


class AIConversationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=8000)
    consent_to_external_processing: bool
    save_history: bool
    model_id: str | None = Field(default=None, min_length=1, max_length=120)


class AIConversationMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=8000)
    consent_to_external_processing: bool
    model_id: str | None = Field(default=None, min_length=1, max_length=120)


class AIConversationSummary(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    expires_at: datetime


class AIConversationListResponse(BaseModel):
    items: list[AIConversationSummary]
    retention_days: int


class AIStoredMessage(BaseModel):
    id: UUID
    role: str
    content: str
    provider: str | None
    model: str | None
    created_at: datetime


class AIConversationDetail(AIConversationSummary):
    messages: list[AIStoredMessage]


class AIConversationTurnResponse(BaseModel):
    conversation_id: UUID
    title: str
    user_message: AIStoredMessage
    assistant_message: AIStoredMessage
    usage: AIUsageResponse
    disclaimer: str
    expires_at: datetime



class AIDesignBriefRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_type: str = Field(min_length=2, max_length=120)
    project_location: str | None = Field(default=None, max_length=240)
    site_area_m2: float | None = Field(default=None, gt=0, le=10_000_000)
    users_and_occupants: str = Field(min_length=2, max_length=3000)
    goals: str = Field(min_length=2, max_length=4000)
    known_spaces: list[str] = Field(default_factory=list, max_length=80)
    constraints: str = Field(default="", max_length=4000)
    language: str = Field(default="auto", pattern="^(auto|fa|en)$")
    model_id: str | None = Field(default=None, min_length=1, max_length=120)
    consent_to_external_processing: bool


class AIDesignBriefResponse(BaseModel):
    usage: AIUsageResponse
    project_intent: str
    users: list[str]
    spaces: list[dict[str, str]]
    area_schedule: list[dict[str, str]]
    site_and_context: list[str]
    functional_relationships: list[str]
    aesthetic_direction: list[str]
    constraints: list[str]
    assumptions: list[str]
    open_questions: list[str]
    risks: list[str]
    language: str
    disclaimer: str


class AIDesignDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    design_question: str = Field(min_length=5, max_length=3000)
    options: list[str] = Field(min_length=2, max_length=6)
    criteria: list[str] = Field(min_length=1, max_length=12)
    criterion_weights: dict[str, float] = Field(default_factory=dict)
    known_evidence: str = Field(default="", max_length=5000)
    unknowns: list[str] = Field(default_factory=list, max_length=30)
    language: str = Field(default="auto", pattern="^(auto|fa|en)$")
    model_id: str | None = Field(default=None, min_length=1, max_length=120)
    consent_to_external_processing: bool


class AIDesignCriterionResult(BaseModel):
    name: str
    weight: float = Field(ge=0, le=100)
    basis: str


class AIDesignOptionScore(BaseModel):
    criterion: str
    score: float = Field(ge=0, le=100)
    evidence: str


class AIDesignOptionResult(BaseModel):
    name: str
    strengths: list[str]
    weaknesses: list[str]
    scores: list[AIDesignOptionScore]


class AIDesignDecisionResponse(BaseModel):
    usage: AIUsageResponse
    decision_question: str
    criteria: list[AIDesignCriterionResult]
    options: list[AIDesignOptionResult]
    trade_offs: list[str]
    missing_evidence: list[str]
    sensitivity_notes: list[str]
    recommendation: str
    caveats: list[str]
    language: str
    disclaimer: str
