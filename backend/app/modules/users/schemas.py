from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProgramOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    label: str


class PromotionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    academic_year: str
    room: str | None = None
    program_id: uuid.UUID


class NotificationPreferences(BaseModel):
    in_app: bool = True
    email_announcements: bool = True
    weekly_digest: bool = False


class UserProfileOut(BaseModel):
    id: uuid.UUID
    email: str
    status: str
    roles: list[str]
    totp_enabled: bool
    display_name: str
    promotion_id: uuid.UUID | None
    program_id: uuid.UUID | None
    preferred_language: str
    avatar_path: str | None
    notification_preferences: dict[str, Any]
    created_at: datetime
    last_login_at: datetime | None


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=120)
    promotion_id: uuid.UUID | None = None
    program_id: uuid.UUID | None = None
    preferred_language: str | None = Field(default=None, pattern="^(fr|ht)$")
    notification_preferences: NotificationPreferences | None = None

