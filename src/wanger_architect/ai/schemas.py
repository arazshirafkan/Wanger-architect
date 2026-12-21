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


from datetime import date, datetime
from uuid import UUID

from pydantic import Field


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

    # Values must be copied from the provider's usage/billing record after review.
    input_tokens: int = Field(ge=0, le=2_000_000)
    output_tokens: int = Field(ge=0, le=2_000_000)


class AIUsageReconciliationResponse(BaseModel):
    id: UUID
    status: str
    input_tokens: int
    output_tokens: int
    actual_cost_usd: str
