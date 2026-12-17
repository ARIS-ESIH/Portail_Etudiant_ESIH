from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.announcements.models import AnnouncementScope, AnnouncementStatus


class AnnouncementCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    content: str = Field(min_length=5, max_length=10000)
    category: str = Field(default="general", min_length=2, max_length=48)
    target_scope: AnnouncementScope = AnnouncementScope.GLOBAL
    target_promotion_ids: list[uuid.UUID] = Field(default_factory=list)
    is_pinned: bool = False
    expires_at: datetime | None = None


class AnnouncementUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    content: str | None = Field(default=None, min_length=5, max_length=10000)
    category: str | None = Field(default=None, min_length=2, max_length=48)
    is_pinned: bool | None = None
    status: AnnouncementStatus | None = None
    expires_at: datetime | None = None


class AnnouncementOut(BaseModel):
    id: uuid.UUID
    title: str
    content: str
    category: str
    target_scope: str
    target_promotion_ids: list[uuid.UUID]
    author_id: uuid.UUID
    is_pinned: bool
    status: str
    published_at: datetime
    expires_at: datetime | None
    attachment_name: str | None
    created_at: datetime

