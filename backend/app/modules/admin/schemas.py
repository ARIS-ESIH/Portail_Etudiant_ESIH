from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.admin.models import FeedbackStatus
from app.modules.users.models import RoleName, UserStatus


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    status: str
    roles: list[str]
    totp_enabled: bool
    created_at: datetime
    last_login_at: datetime | None


class UpdateUserStatusRequest(BaseModel):
    status: UserStatus


class UpdateUserRolesRequest(BaseModel):
    roles: list[RoleName] = Field(min_length=1)


class CreateProgramRequest(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    label: str = Field(min_length=2, max_length=120)


class CreatePromotionRequest(BaseModel):
    label: str = Field(min_length=2, max_length=80)
    academic_year: str = Field(min_length=4, max_length=16)
    program_id: uuid.UUID


class FeedbackCreateRequest(BaseModel):
    category: str = Field(default="bug", pattern="^(bug|idea)$")
    message: str = Field(min_length=5, max_length=3000)
    page_url: str = Field(default="/", max_length=255)


class FeedbackStatusUpdateRequest(BaseModel):
    status: FeedbackStatus


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None
    category: str
    message: str
    page_url: str
    status: str
    created_at: datetime

