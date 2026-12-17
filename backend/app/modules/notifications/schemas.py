from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    notification_type: str
    title: str
    body: str
    link: str | None
    is_read: bool
    channel: str
    created_at: datetime


class NotificationListResponse(BaseModel):
    unread_count: int
    items: list[NotificationOut]

