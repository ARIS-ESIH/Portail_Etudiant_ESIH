from __future__ import annotations

import csv
import io
import uuid
from datetime import time

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, require_roles, verify_csrf
from app.modules.timetable.models import TimetableEntry
from app.modules.timetable.schemas import (
    TimetableCsvImportResponse,
    TimetableEntryCreate,
    TimetableEntryOut,
    TimetableEntryUpdate,
)
from app.modules.users.models import Promotion, RoleName, User

router = APIRouter(prefix="/timetable", tags=["Emplois du temps"])

MAX_CSV_BYTES = 2 * 1024 * 1024  # 2 Mo max pour un fichier CSV d'emploi du temps
REQUIRED_CSV_COLUMNS = {
    "course_code",
    "course_title",
    "teacher_name",
    "room",
    "day_of_week",
    "start_time",
    "end_time",
}


def _parse_hhmm(raw: str, row_num: int, field_name: str) -> time:
    try:
        parts = raw.strip().split(":")
        return time(hour=int(parts[0]), minute=int(parts[1]))
    except (ValueError, IndexError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ligne {row_num} : format d'heure invalide pour '{field_name}' (attendu HH:MM).",
        ) from exc


@router.get("", response_model=list[TimetableEntryOut])
async def get_timetable(
    promotion_id: uuid.UUID | None = Query(default=None),
    day_of_week: int | None = Query(default=None, ge=1, le=7),
    week_label: str = Query(default="standard", max_length=32),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TimetableEntryOut]:
    """Consultation de l'emploi du temps par promotion et par jour (F5).

    Par défaut, utilise la promotion du profil de l'étudiant connecté.
    """
    target_promo = promotion_id
    if target_promo is None and current_user.profile is not None:
        target_promo = current_user.profile.promotion_id

    if target_promo is None:
        return []

    stmt = (
        select(TimetableEntry)
        .where(
            TimetableEntry.promotion_id == target_promo,
            TimetableEntry.week_label == week_label,
        )
        .order_by(TimetableEntry.day_of_week.asc(), TimetableEntry.start_time.asc())
    )
    if day_of_week is not None:
        stmt = stmt.where(TimetableEntry.day_of_week == day_of_week)

    rows = (await db.execute(stmt)).scalars().all()
    return [TimetableEntryOut.model_validate(row) for row in rows]


@router.post(
    "",
    response_model=TimetableEntryOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_timetable_entry(
    payload: TimetableEntryCreate,
    request: Request,
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> TimetableEntryOut:
    """Ajoute une séance de cours à l'emploi du temps (administrateur uniquement)."""
    promo = (
        await db.execute(select(Promotion).where(Promotion.id == payload.promotion_id))
    ).scalar_one_or_none()
    if promo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion introuvable.")

    entry = TimetableEntry(
        course_code=payload.course_code.strip().upper(),
        course_title=payload.course_title.strip(),
        teacher_name=payload.teacher_name.strip(),
        room=payload.room.strip(),
        day_of_week=payload.day_of_week,
        start_time=payload.start_time,
        end_time=payload.end_time,
        promotion_id=payload.promotion_id,
        week_label=payload.week_label.strip(),
        change_note=payload.change_note.strip() if payload.change_note else None,
    )
    db.add(entry)
    await db.flush()

    await record_audit(
        db,
        action="timetable.entry_created",
        target_type="timetable",
        actor_id=admin_user.id,
        target_id=entry.id,
        details={"promotion_id": str(payload.promotion_id), "course_code": entry.course_code},
        request=request,
    )
    await db.commit()
    await db.refresh(entry)
    return TimetableEntryOut.model_validate(entry)


@router.patch(
    "/{entry_id}",
    response_model=TimetableEntryOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_timetable_entry(
    entry_id: uuid.UUID,
    payload: TimetableEntryUpdate,
    request: Request,
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> TimetableEntryOut:
    """Met à jour une séance (ex. changement de salle ou d'horaire) et journalise."""
    entry = (
        await db.execute(select(TimetableEntry).where(TimetableEntry.id == entry_id))
    ).scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Séance introuvable.")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is not None or field == "change_note":
            setattr(entry, field, value.strip() if isinstance(value, str) else value)

    if entry.end_time <= entry.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="L'heure de fin doit être postérieure à l'heure de début.",
        )

    await record_audit(
        db,
        action="timetable.entry_updated",
        target_type="timetable",
        actor_id=admin_user.id,
        target_id=entry.id,
        details={"fields": sorted(updates.keys()), "change_note": entry.change_note},
        request=request,
    )
    await db.commit()
    await db.refresh(entry)
    return TimetableEntryOut.model_validate(entry)


@router.post(
    "/import-csv",
    response_model=TimetableCsvImportResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def import_timetable_csv(
    request: Request,
    promotion_id: uuid.UUID = Form(...),
    week_label: str = Form("standard"),
    replace_existing: bool = Form(True),
    file: UploadFile = File(...),
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> TimetableCsvImportResponse:
    """Importe l'emploi du temps d'une promotion depuis un fichier CSV (F5 — Critère V1 #3).

    Colonnes attendues : course_code,course_title,teacher_name,room,day_of_week,start_time,end_time
    (colonne facultative : change_note).
    """
    promo = (
        await db.execute(select(Promotion).where(Promotion.id == promotion_id))
    ).scalar_one_or_none()
    if promo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion introuvable.")

    raw_bytes = await file.read(MAX_CSV_BYTES + 1)
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Le fichier CSV dépasse la taille maximale autorisée (2 Mo).",
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier CSV doit être encodé en UTF-8.",
        ) from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED_CSV_COLUMNS.issubset(set(reader.fieldnames)):
        missing = sorted(REQUIRED_CSV_COLUMNS - set(reader.fieldnames or []))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Colonnes CSV manquantes : {', '.join(missing)}.",
        )

    new_entries: list[TimetableEntry] = []
    for row_num, row in enumerate(reader, start=2):
        try:
            day = int((row.get("day_of_week") or "").strip())
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ligne {row_num} : day_of_week doit être un entier entre 1 et 7.",
            ) from exc
        if day < 1 or day > 7:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ligne {row_num} : day_of_week doit être compris entre 1 et 7.",
            )

        start = _parse_hhmm(row.get("start_time") or "", row_num, "start_time")
        end = _parse_hhmm(row.get("end_time") or "", row_num, "end_time")
        if end <= start:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ligne {row_num} : end_time doit être postérieure à start_time.",
            )

        course_code = (row.get("course_code") or "").strip().upper()
        course_title = (row.get("course_title") or "").strip()
        teacher_name = (row.get("teacher_name") or "").strip()
        room = (row.get("room") or "").strip()
        if not all([course_code, course_title, teacher_name, room]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ligne {row_num} : tous les champs obligatoires doivent être renseignés.",
            )

        new_entries.append(
            TimetableEntry(
                course_code=course_code,
                course_title=course_title,
                teacher_name=teacher_name,
                room=room,
                day_of_week=day,
                start_time=start,
                end_time=end,
                promotion_id=promotion_id,
                week_label=week_label.strip(),
                change_note=(row.get("change_note") or "").strip() or None,
            )
        )

    if replace_existing:
        await db.execute(
            delete(TimetableEntry).where(
                TimetableEntry.promotion_id == promotion_id,
                TimetableEntry.week_label == week_label.strip(),
            )
        )

    db.add_all(new_entries)
    await record_audit(
        db,
        action="timetable.csv_imported",
        target_type="timetable",
        actor_id=admin_user.id,
        target_id=promotion_id,
        details={
            "imported_count": len(new_entries),
            "week_label": week_label.strip(),
            "replace_existing": replace_existing,
        },
        request=request,
    )
    await db.commit()

    return TimetableCsvImportResponse(
        imported_count=len(new_entries),
        replaced_existing=replace_existing,
        promotion_id=promotion_id,
        week_label=week_label.strip(),
    )
