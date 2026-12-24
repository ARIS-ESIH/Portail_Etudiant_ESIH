from __future__ import annotations

import uuid
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SlotLiteral = Literal["morning", "midday"]
IntraLiteral = Literal["exam", "homework"]


class CourseModuleCreate(BaseModel):
    promotion_id: uuid.UUID
    course_code: str = Field(min_length=2, max_length=32)
    course_title: str = Field(min_length=2, max_length=160)
    teacher_name: str = Field(min_length=2, max_length=120)
    start_date: date
    total_hours: Literal[30, 60] = 30
    slot: SlotLiteral = "morning"
    intra_mode: IntraLiteral = "exam"
    final_room: str | None = Field(default=None, max_length=64)
    change_note: str | None = Field(default=None, max_length=255)

    @field_validator("start_date")
    @classmethod
    def must_be_monday(cls, v: date) -> date:
        if v.isoweekday() != 1:
            raise ValueError("Un bloc intensif doit commencer un lundi.")
        return v


class CourseModuleUpdate(BaseModel):
    course_title: str | None = Field(default=None, min_length=2, max_length=160)
    teacher_name: str | None = Field(default=None, min_length=2, max_length=120)
    intra_mode: IntraLiteral | None = None
    final_room: str | None = Field(default=None, max_length=64)
    change_note: str | None = Field(default=None, max_length=255)


class CourseModuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    promotion_id: uuid.UUID
    course_code: str
    course_title: str
    teacher_name: str
    start_date: date
    total_hours: int
    slot: str
    intra_mode: str
    final_room: str | None
    change_note: str | None
    updated_at: datetime


class ModuleSummary(CourseModuleOut):
    end_date: date
    intra_date: date
    final_date: date
    slot_label: str
    days_done: int
    days_total: int
    hours_done: int


class SessionOut(BaseModel):
    date: date
    start_time: time
    end_time: time
    kind: str
    module_id: uuid.UUID
    course_code: str
    course_title: str
    teacher_name: str
    room: str | None
    note: str | None
    change_note: str | None = None


class PromotionInfo(BaseModel):
    id: uuid.UUID
    label: str
    room: str | None


class WeekOut(BaseModel):
    promotion: PromotionInfo | None
    week_start: date
    week_end: date
    sessions: list[SessionOut]


class OverviewOut(BaseModel):
    promotion: PromotionInfo | None
    today: date
    current_modules: list[ModuleSummary]
    upcoming_modules: list[ModuleSummary]
    next_session: SessionOut | None
    upcoming_exams: list[SessionOut]
    changes: list[ModuleSummary]


class TimetableCsvImportResponse(BaseModel):
    imported_count: int
    replaced_existing: bool
    promotion_id: uuid.UUID
