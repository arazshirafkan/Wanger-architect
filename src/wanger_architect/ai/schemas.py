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
