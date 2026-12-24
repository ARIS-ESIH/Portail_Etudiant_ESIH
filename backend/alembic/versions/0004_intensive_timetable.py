"""Emploi du temps intensif : matières par blocs (course_modules) et salle attitrée par classe.

Remplace l'ancien emploi du temps hebdomadaire récurrent (timetable_entries).

Revision ID: 0004_intensive_timetable
Revises: 0003_sprint3_modules
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_intensive_timetable"
down_revision: str | None = "0003_sprint3_modules"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("promotions") as batch:
        batch.add_column(sa.Column("room", sa.String(length=64), nullable=True))

    op.create_table(
        "course_modules",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("promotion_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("course_code", sa.String(length=32), nullable=False),
        sa.Column("course_title", sa.String(length=160), nullable=False),
        sa.Column("teacher_name", sa.String(length=120), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("total_hours", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("slot", sa.String(length=16), nullable=False, server_default="morning"),
        sa.Column("intra_mode", sa.String(length=16), nullable=False, server_default="exam"),
        sa.Column("final_room", sa.String(length=64), nullable=True),
        sa.Column("change_note", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["promotion_id"], ["promotions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_course_modules_promotion_id", "course_modules", ["promotion_id"], unique=False)
    op.create_index("ix_course_modules_course_code", "course_modules", ["course_code"], unique=False)
    op.create_index("ix_course_modules_start_date", "course_modules", ["start_date"], unique=False)

    op.drop_table("timetable_entries")


def downgrade() -> None:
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
    op.drop_table("course_modules")
    with op.batch_alter_table("promotions") as batch:
        batch.drop_column("room")
