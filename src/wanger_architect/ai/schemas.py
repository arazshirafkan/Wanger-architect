from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AICompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=8000)
    consent_to_external_processing: bool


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


class AIConversationMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=8000)
    consent_to_external_processing: bool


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
