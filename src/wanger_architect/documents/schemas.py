from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    original_name: str
    content_type: str
    size_bytes: int
    sha256: str
    created_at: datetime
