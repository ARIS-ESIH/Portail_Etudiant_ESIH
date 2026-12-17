from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.clubs.models import MembershipStatus


class ClubCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(min_length=2, max_length=80, pattern="^[a-z0-9-]+$")
    category: str = Field(default="technique", min_length=2, max_length=48)
    description: str = Field(min_length=10, max_length=5000)
    manager_id: uuid.UUID | None = None


class ClubUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=48)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    is_active: bool | None = None


class ClubOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    category: str
    description: str
    manager_id: uuid.UUID | None
    is_active: bool
    created_at: datetime


class ClubJoinRequest(BaseModel):
    motivation: str = Field(default="", max_length=500)


class MembershipDecisionRequest(BaseModel):
    status: MembershipStatus


class ClubMembershipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    club_id: uuid.UUID
    user_id: uuid.UUID
    motivation: str
    status: str
    created_at: datetime

