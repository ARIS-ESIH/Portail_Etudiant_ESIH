from __future__ import annotations

import uuid
from datetime import datetime, time

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimetableEntryCreate(BaseModel):
    course_code: str = Field(min_length=2, max_length=32)
    course_title: str = Field(min_length=2, max_length=160)
    teacher_name: str = Field(min_length=2, max_length=120)
    room: str = Field(min_length=1, max_length=64)
    day_of_week: int = Field(ge=1, le=7)
    start_time: time
    end_time: time
    promotion_id: uuid.UUID
    week_label: str = Field(default="standard", min_length=1, max_length=32)
    change_note: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_times(self) -> TimetableEntryCreate:
        if self.end_time <= self.start_time:
            raise ValueError("L'heure de fin doit être postérieure à l'heure de début.")
        return self


class TimetableEntryUpdate(BaseModel):
    room: str | None = Field(default=None, min_length=1, max_length=64)
    teacher_name: str | None = Field(default=None, min_length=2, max_length=120)
    day_of_week: int | None = Field(default=None, ge=1, le=7)
    start_time: time | None = None
    end_time: time | None = None
    change_note: str | None = Field(default=None, max_length=255)


class TimetableEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    course_code: str
    course_title: str
    teacher_name: str
    room: str
    day_of_week: int
    start_time: time
    end_time: time
    promotion_id: uuid.UUID
    week_label: str
    change_note: str | None
    updated_at: datetime


class TimetableCsvImportResponse(BaseModel):
    imported_count: int
    replaced_existing: bool
    promotion_id: uuid.UUID
    week_label: str

