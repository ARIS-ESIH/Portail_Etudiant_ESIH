from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.events.models import EventCategory, OrganizerType


class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=5000)
    category: EventCategory = EventCategory.SCHOOL_EVENT
    location: str = Field(default="", max_length=160)
    starts_at: datetime
    ends_at: datetime
    organizer_type: OrganizerType = OrganizerType.SCHOOL
    organizer_name: str = Field(default="ESIH", min_length=2, max_length=120)
    promotion_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> EventCreate:
        if self.ends_at < self.starts_at:
            raise ValueError("La date de fin doit être postérieure ou égale à la date de début.")
        return self


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    category: str
    location: str
    starts_at: datetime
    ends_at: datetime
    organizer_type: str
    organizer_name: str
    promotion_id: uuid.UUID | None
    created_by: uuid.UUID
    created_at: datetime

