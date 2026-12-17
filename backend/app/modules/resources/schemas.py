from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.resources.models import ResourceType, ValidationStatus


class ResourceLinkCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    resource_type: ResourceType = ResourceType.LINK
    course_name: str = Field(min_length=2, max_length=120)
    promotion_id: uuid.UUID | None = None
    external_url: str = Field(min_length=8, max_length=500, pattern="^https?://")


class ResourceValidateRequest(BaseModel):
    status: ValidationStatus


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    resource_type: str
    course_name: str
    promotion_id: uuid.UUID | None
    original_filename: str | None
    file_size: int | None
    external_url: str | None
    uploader_id: uuid.UUID
    validation_status: str
    validated_by: uuid.UUID | None
    created_at: datetime

