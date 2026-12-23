from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(min_length=20, max_length=8192)
    nonce: str = Field(min_length=32, max_length=128)
    channel: Literal["browser", "telegram_mini_app"]
    init_data: str | None = Field(default=None, max_length=8192)

    @model_validator(mode="after")
    def validate_channel_proof(self) -> "GoogleLoginRequest":
        if self.channel == "telegram_mini_app" and not self.init_data:
            raise ValueError("Telegram Mini App login requires signed init_data")
        if self.channel == "browser" and self.init_data is not None:
            raise ValueError("Browser login must not include Telegram init_data")
        return self


class GoogleChallengeResponse(BaseModel):
    nonce: str
    expires_in: int = 300


class PreferencesUpdate(BaseModel):
    preferred_language: Literal["en", "fa"]


class TelegramLinkRequest(BaseModel):
    init_data: str = Field(min_length=20, max_length=8192)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None
    display_name: str | None
    preferred_language: str
    role: str


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=256)


class AccountDeletionRequest(BaseModel):
    confirmation: Literal["DELETE MY ACCOUNT"]


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    csrf_token: str | None = None
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int
    refresh_expires_in: int
    user: UserResponse


class DeviceSessionResponse(BaseModel):
    family_id: UUID
    channel: str
    created_at: datetime
    last_used_at: datetime | None
    expires_at: datetime
    revoked_at: datetime | None


class DeviceSessionListResponse(BaseModel):
    sessions: list[DeviceSessionResponse]
