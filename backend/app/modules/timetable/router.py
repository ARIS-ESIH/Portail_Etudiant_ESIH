from __future__ import annotations

import csv
import io
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, require_roles, verify_csrf
from app.modules.timetable import service
from app.modules.timetable.models import CourseModule, IntraMode, ModuleSlot
from app.modules.timetable.schemas import (
    CourseModuleCreate,
    CourseModuleOut,
    CourseModuleUpdate,
    ModuleSummary,
    OverviewOut,
    PromotionInfo,
    SessionOut,
    TimetableCsvImportResponse,
    WeekOut,
)
from app.modules.users.models import Promotion, RoleName, User

router = APIRouter(prefix="/timetable", tags=["Emplois du temps"])

MAX_CSV_BYTES = 2 * 1024 * 1024
REQUIRED_CSV_COLUMNS = {"course_code", "course_title", "teacher_name", "start_date", "hours", "slot"}
SLOT_ALIASES = {
    "morning": ModuleSlot.MORNING.value,
    "matin": ModuleSlot.MORNING.value,
    "8-11": ModuleSlot.MORNING.value,
    "midday": ModuleSlot.MIDDAY.value,
    "midi": ModuleSlot.MIDDAY.value,
    "11-14": ModuleSlot.MIDDAY.value,
}
INTRA_ALIASES = {
    "": IntraMode.EXAM.value,
    "exam": IntraMode.EXAM.value,
    "examen": IntraMode.EXAM.value,
    "homework": IntraMode.HOMEWORK.value,
    "devoir": IntraMode.HOMEWORK.value,
}


# --------------------------------------------------------------------------- helpers


async def _resolve_promotion(
    db: AsyncSession, current_user: User, promotion_id: uuid.UUID | None
) -> Promotion | None:
    """Un étudiant ne voit que sa classe ; enseignants et admins peuvent choisir une classe."""
    own = current_user.profile.promotion_id if current_user.profile else None
    privileged = current_user.has_role(RoleName.ADMIN) or current_user.has_role(RoleName.TEACHER)
    target = promotion_id if (promotion_id is not None and privileged) else own
    if target is None:
        return None
    return (await db.execute(select(Promotion).where(Promotion.id == target))).scalar_one_or_none()


async def _modules_for(db: AsyncSession, promotion_id: uuid.UUID) -> list[CourseModule]:
    rows = await db.execute(
        select(CourseModule)
        .where(CourseModule.promotion_id == promotion_id)
        .order_by(CourseModule.start_date, CourseModule.slot)
    )
    return service.sort_modules(list(rows.scalars().all()))


def _summary(module: CourseModule, today: date) -> ModuleSummary:
    base = CourseModuleOut.model_validate(module).model_dump()
    return ModuleSummary(
        **base,
        end_date=service.end_date(module),
        intra_date=service.intra_date(module),
        final_date=service.final_date(module),
        slot_label=service.SLOT_LABELS.get(module.slot, module.slot),
        **service.module_progress(module, today),
    )


def _session_out(s: service.Session) -> SessionOut:
    return SessionOut(**{k: getattr(s, k) for k in SessionOut.model_fields})


def _promo_info(promo: Promotion | None) -> PromotionInfo | None:
    return PromotionInfo(id=promo.id, label=promo.label, room=promo.room) if promo else None


async def _check_slot_free(db: AsyncSession, candidate: CourseModule, ignore_id: uuid.UUID | None = None) -> None:
    for other in await _modules_for(db, candidate.promotion_id):
        if other.id == ignore_id or other.slot != candidate.slot:
            continue
        if service.overlaps(
            candidate.start_date, service.end_date(candidate), other.start_date, service.end_date(other)
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Le créneau {service.SLOT_LABELS[candidate.slot]} est déjà occupé par "
                    f"{other.course_code} du {other.start_date:%d/%m} au {service.end_date(other):%d/%m}."
                ),
            )


# --------------------------------------------------------------------------- consultation


@router.get("", response_model=WeekOut)
async def get_week(
    week_start: date | None = Query(default=None, description="N'importe quel jour de la semaine voulue"),
    promotion_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WeekOut:
    """Séances d'une semaine (lundi–vendredi) pour la classe de l'utilisateur."""
    ref = week_start or service.today_esih()
    monday = ref - timedelta(days=ref.isoweekday() - 1)
    friday = monday + timedelta(days=4)
    promo = await _resolve_promotion(db, current_user, promotion_id)
    sessions: list[SessionOut] = []
    if promo is not None:
        modules = await _modules_for(db, promo.id)
        sessions = [_session_out(s) for s in service.build_sessions(modules, promo.room, monday, friday)]
    return WeekOut(promotion=_promo_info(promo), week_start=monday, week_end=friday, sessions=sessions)


@router.get("/overview", response_model=OverviewOut)
async def get_overview(
    promotion_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OverviewOut:
    """Synthèse pour le tableau de bord : bloc en cours, prochaine séance, examens, changements."""
    today = service.today_esih()
    promo = await _resolve_promotion(db, current_user, promotion_id)
    if promo is None:
        return OverviewOut(
            promotion=None, today=today, current_modules=[], upcoming_modules=[],
            next_session=None, upcoming_exams=[], changes=[],
        )
    modules = await _modules_for(db, promo.id)
    current = [m for m in modules if service.is_active_on(m, today)]
    upcoming = [m for m in modules if m.start_date > today][:2]
    now = service.now_esih()
    horizon = service.build_sessions(modules, promo.room, today, today + timedelta(weeks=6))
    future = [s for s in horizon if s.ends_at > now]
    exams = [s for s in future if s.kind != service.KIND_CLASS]
    # Un seul final par jour suffit (journée commune à toutes les matières)
    seen_final: set[date] = set()
    dedup_exams: list[SessionOut] = []
    for s in exams:
        if s.kind == service.KIND_FINAL:
            if s.date in seen_final:
                continue
            seen_final.add(s.date)
        dedup_exams.append(_session_out(s))
    changes = [m for m in current + upcoming if m.change_note and m.change_note.strip()]
    return OverviewOut(
        promotion=_promo_info(promo),
        today=today,
        current_modules=[_summary(m, today) for m in current],
        upcoming_modules=[_summary(m, today) for m in upcoming],
        next_session=_session_out(future[0]) if future else None,
        upcoming_exams=dedup_exams[:4],
        changes=[_summary(m, today) for m in changes],
    )


@router.get("/modules", response_model=list[ModuleSummary])
async def list_modules(
    promotion_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ModuleSummary]:
    """Toutes les matières (passées, en cours, à venir) de la classe."""
    promo = await _resolve_promotion(db, current_user, promotion_id)
    if promo is None:
        return []
    today = service.today_esih()
    return [_summary(m, today) for m in await _modules_for(db, promo.id)]


# --------------------------------------------------------------------------- administration


@router.post(
    "/modules",
    response_model=CourseModuleOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_module(
    payload: CourseModuleCreate,
    request: Request,
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> CourseModuleOut:
    promo = (await db.execute(select(Promotion).where(Promotion.id == payload.promotion_id))).scalar_one_or_none()
    if promo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Classe introuvable.")
    module = CourseModule(
        promotion_id=payload.promotion_id,
        course_code=payload.course_code.strip().upper(),
        course_title=payload.course_title.strip(),
        teacher_name=payload.teacher_name.strip(),
        start_date=payload.start_date,
        total_hours=payload.total_hours,
        slot=payload.slot,
        intra_mode=payload.intra_mode,
        final_room=(payload.final_room or "").strip() or None,
        change_note=(payload.change_note or "").strip() or None,
    )
    await _check_slot_free(db, module)
    db.add(module)
    await db.flush()
    await record_audit(
        db, action="timetable.module_created", target_type="timetable", actor_id=admin_user.id,
        target_id=module.id, details={"promotion_id": str(promo.id), "course_code": module.course_code},
        request=request,
    )
    await db.commit()
    await db.refresh(module)
    return CourseModuleOut.model_validate(module)


@router.patch("/modules/{module_id}", response_model=CourseModuleOut, dependencies=[Depends(verify_csrf)])
async def update_module(
    module_id: uuid.UUID,
    payload: CourseModuleUpdate,
    request: Request,
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> CourseModuleOut:
    """Modification (ex. professeur remplacé, note de changement, salle du final)."""
    module = (await db.execute(select(CourseModule).where(CourseModule.id == module_id))).scalar_one_or_none()
    if module is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matière introuvable.")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        if value is None and field not in {"change_note", "final_room"}:
            continue
        setattr(module, field, value)
    await record_audit(
        db, action="timetable.module_updated", target_type="timetable", actor_id=admin_user.id,
        target_id=module.id, details={"fields": sorted(updates.keys()), "change_note": module.change_note},
        request=request,
    )
    await db.commit()
    await db.refresh(module)
    return CourseModuleOut.model_validate(module)


@router.delete("/modules/{module_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(verify_csrf)])
async def delete_module(
    module_id: uuid.UUID,
    request: Request,
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> None:
    module = (await db.execute(select(CourseModule).where(CourseModule.id == module_id))).scalar_one_or_none()
    if module is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matière introuvable.")
    await db.delete(module)
    await record_audit(
        db, action="timetable.module_deleted", target_type="timetable", actor_id=admin_user.id,
        target_id=module_id, details={"course_code": module.course_code}, request=request,
    )
    await db.commit()


def _bad(row_num: int, msg: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Ligne {row_num} : {msg}")


@router.post(
    "/import-csv",
    response_model=TimetableCsvImportResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def import_timetable_csv(
    request: Request,
    promotion_id: uuid.UUID = Form(...),
    room: str = Form(""),
    replace_existing: bool = Form(True),
    file: UploadFile = File(...),
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> TimetableCsvImportResponse:
    """Importe le planning intensif d'une classe.

    Colonnes : course_code,course_title,teacher_name,start_date (AAAA-MM-JJ, un lundi),
    hours (30 ou 60), slot (matin|midi) ; facultatives : intra_mode (examen|devoir),
    final_room, change_note. Le champ « room » met à jour la salle attitrée de la classe.
    """
    promo = (await db.execute(select(Promotion).where(Promotion.id == promotion_id))).scalar_one_or_none()
    if promo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Classe introuvable.")

    raw = await file.read(MAX_CSV_BYTES + 1)
    if len(raw) > MAX_CSV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Le fichier CSV dépasse la taille maximale autorisée (2 Mo).",
        )
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Le fichier CSV doit être encodé en UTF-8.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED_CSV_COLUMNS.issubset(set(reader.fieldnames)):
        missing = sorted(REQUIRED_CSV_COLUMNS - set(reader.fieldnames or []))
        raise HTTPException(status_code=400, detail=f"Colonnes CSV manquantes : {', '.join(missing)}.")

    new_modules: list[CourseModule] = []
    for row_num, row in enumerate(reader, start=2):
        cell = {k: (v or "").strip() for k, v in row.items() if k}
        if not all(cell.get(k) for k in ("course_code", "course_title", "teacher_name")):
            raise _bad(row_num, "code, intitulé et professeur sont obligatoires.")
        try:
            start = date.fromisoformat(cell["start_date"])
        except ValueError as exc:
            raise _bad(row_num, "start_date doit être au format AAAA-MM-JJ.") from exc
        if start.isoweekday() != 1:
            raise _bad(row_num, "start_date doit être un lundi.")
        if cell["hours"] not in {"30", "60"}:
            raise _bad(row_num, "hours doit valoir 30 ou 60.")
        slot = SLOT_ALIASES.get(cell["slot"].lower())
        if slot is None:
            raise _bad(row_num, "slot doit valoir « matin » (8 h–11 h) ou « midi » (11 h–14 h).")
        intra = INTRA_ALIASES.get(cell.get("intra_mode", "").lower())
        if intra is None:
            raise _bad(row_num, "intra_mode doit valoir « examen » ou « devoir ».")
        candidate = CourseModule(
            id=uuid.uuid4(),
            promotion_id=promotion_id,
            course_code=cell["course_code"].upper(),
            course_title=cell["course_title"],
            teacher_name=cell["teacher_name"],
            start_date=start,
            total_hours=int(cell["hours"]),
            slot=slot,
            intra_mode=intra,
            final_room=cell.get("final_room") or None,
            change_note=cell.get("change_note") or None,
        )
        for other in new_modules:
            if other.slot == slot and service.overlaps(
                start, service.end_date(candidate), other.start_date, service.end_date(other)
            ):
                raise _bad(row_num, f"chevauche {other.course_code} sur le même créneau.")
        new_modules.append(candidate)

    if replace_existing:
        await db.execute(delete(CourseModule).where(CourseModule.promotion_id == promotion_id))
    else:
        for m in new_modules:
            await _check_slot_free(db, m)
    if room.strip():
        promo.room = room.strip()

    db.add_all(new_modules)
    await record_audit(
        db, action="timetable.csv_imported", target_type="timetable", actor_id=admin_user.id,
        target_id=promotion_id,
        details={"imported_count": len(new_modules), "replace_existing": replace_existing, "room": promo.room},
        request=request,
    )
    await db.commit()
    return TimetableCsvImportResponse(
        imported_count=len(new_modules), replaced_existing=replace_existing, promotion_id=promotion_id
    )
