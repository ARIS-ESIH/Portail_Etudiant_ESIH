"""Sprint 2 V1 schema: announcements, announcement_promotions, events, timetable_entries.

Revision ID: 0002_sprint2_core
Revises: 0001_initial_v1
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_sprint2_core"
down_revision: str | None = "0001_initial_v1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "announcements",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False, server_default="general"),
        sa.Column("target_scope", sa.String(length=24), nullable=False, server_default="global"),
        sa.Column("author_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("is_pinned", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="published"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attachment_name", sa.String(length=255), nullable=True),
        sa.Column("attachment_path", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_announcements_category", "announcements", ["category"], unique=False)
    op.create_index("ix_announcements_target_scope", "announcements", ["target_scope"], unique=False)
    op.create_index("ix_announcements_author_id", "announcements", ["author_id"], unique=False)
    op.create_index("ix_announcements_is_pinned", "announcements", ["is_pinned"], unique=False)
    op.create_index("ix_announcements_status", "announcements", ["status"], unique=False)
    op.create_index("ix_announcements_published_at", "announcements", ["published_at"], unique=False)

    op.create_table(
        "announcement_promotions",
        sa.Column("announcement_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("promotion_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(["announcement_id"], ["announcements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["promotion_id"], ["promotions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("announcement_id", "promotion_id"),
    )

    op.create_table(
        "events",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="school_event"),
        sa.Column("location", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organizer_type", sa.String(length=16), nullable=False, server_default="school"),
        sa.Column("organizer_name", sa.String(length=120), nullable=False, server_default="ESIH"),
        sa.Column("promotion_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("created_by", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["promotion_id"], ["promotions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_events_category", "events", ["category"], unique=False)
    op.create_index("ix_events_starts_at", "events", ["starts_at"], unique=False)
    op.create_index("ix_events_promotion_id", "events", ["promotion_id"], unique=False)

    op.create_table(
        "timetable_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("course_code", sa.String(length=32), nullable=False),
        sa.Column("course_title", sa.String(length=160), nullable=False),
        sa.Column("teacher_name", sa.String(length=120), nullable=False),
        sa.Column("room", sa.String(length=64), nullable=False),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("promotion_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("week_label", sa.String(length=32), nullable=False, server_default="standard"),
        sa.Column("change_note", sa.String(length=255), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["promotion_id"], ["promotions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_timetable_entries_course_code", "timetable_entries", ["course_code"], unique=False)
    op.create_index("ix_timetable_entries_day_of_week", "timetable_entries", ["day_of_week"], unique=False)
    op.create_index("ix_timetable_entries_promotion_id", "timetable_entries", ["promotion_id"], unique=False)
    op.create_index("ix_timetable_entries_week_label", "timetable_entries", ["week_label"], unique=False)


def downgrade() -> None:
    op.drop_table("timetable_entries")
    op.drop_table("events")
    op.drop_table("announcement_promotions")
    op.drop_table("announcements")

