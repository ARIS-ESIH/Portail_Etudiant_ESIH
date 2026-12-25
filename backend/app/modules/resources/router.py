from __future__ import annotations

import uuid
from pathlib import Path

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
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.antivirus import AntivirusUnavailable, scan_bytes
from app.core.config import get_settings
from app.core.text import normalize_label
from app.db.session import get_db
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, require_roles, verify_csrf
from app.modules.resources.models import Resource, ResourceType, ValidationStatus
from app.modules.resources.schemas import (
    ResourceLinkCreate,
    ResourceOut,
    ResourceValidateRequest,
)
from app.modules.timetable.teaching import teaching_of
from app.modules.users.models import RoleName, User

router = APIRouter(prefix="/resources", tags=["Ressources pédagogiques"])

ALLOWED_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".ppt", ".pptx", ".doc", ".docx", ".txt", ".md", ".zip", ".png", ".jpg", ".jpeg"}
)
# Signatures attendues au début du fichier, pour refuser un exécutable renommé en .pdf (annexe C, point 7)
OLE_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
MAGIC_BYTES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".zip": (b"PK\x03\x04",),
    ".docx": (b"PK\x03\x04",),
    ".pptx": (b"PK\x03\x04",),
    ".doc": (OLE_SIGNATURE,),
    ".ppt": (OLE_SIGNATURE,),
}


def content_matches_extension(content: bytes, ext: str) -> bool:
    if ext in (".txt", ".md"):
        if b"\x00" in content[:8192]:
            return False
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            return False
        return True
    return any(content.startswith(sig) for sig in MAGIC_BYTES.get(ext, ()))


UPLOAD_ROLES = (RoleName.ADMIN, RoleName.TEACHER, RoleName.DELEGATE, RoleName.STUDENT)
VALIDATOR_ROLES = (RoleName.ADMIN, RoleName.TEACHER)


def _initial_validation_status(user: User) -> tuple[str, uuid.UUID | None]:
    """Enseignants et admins publient directement ; étudiants et délégués passent par validation."""
    if user.has_role(RoleName.ADMIN) or user.has_role(RoleName.TEACHER):
        return ValidationStatus.APPROVED.value, user.id
    return ValidationStatus.PENDING.value, None


@router.get("", response_model=list[ResourceOut])
async def list_resources(
    course_name: str | None = Query(default=None, max_length=120),
    resource_type: str | None = Query(default=None, max_length=24),
    validation_status: str | None = Query(default=None, max_length=24),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ResourceOut]:
    """Liste des ressources pédagogiques classées par cours et promotion (F6)."""
    is_validator = current_user.has_role(RoleName.ADMIN) or current_user.has_role(RoleName.TEACHER)
    stmt = select(Resource).order_by(Resource.created_at.desc())

    if is_validator:
        if validation_status:
            stmt = stmt.where(Resource.validation_status == validation_status)
    else:
        stmt = stmt.where(
            or_(
                Resource.validation_status == ValidationStatus.APPROVED.value,
                Resource.uploader_id == current_user.id,
            )
        )

    if course_name:
        stmt = stmt.where(Resource.course_name.ilike(f"%{course_name.strip()}%"))
    if resource_type:
        stmt = stmt.where(Resource.resource_type == resource_type)

    rows = (await db.execute(stmt)).scalars().all()
    return [ResourceOut.model_validate(row) for row in rows]


@router.post(
    "/link",
    response_model=ResourceOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_link_resource(
    payload: ResourceLinkCreate,
    request: Request,
    current_user: User = Depends(require_roles(*UPLOAD_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> ResourceOut:
    """Ajoute un lien pédagogique externe (auto-validé pour enseignant/admin, sinon en attente)."""
    val_status, validated_by = _initial_validation_status(current_user)
    resource = Resource(
        title=payload.title.strip(),
        resource_type=payload.resource_type.value,
        course_name=payload.course_name.strip(),
        promotion_id=payload.promotion_id,
        external_url=payload.external_url.strip(),
        uploader_id=current_user.id,
        validation_status=val_status,
        validated_by=validated_by,
    )
    db.add(resource)
    await db.flush()

    await record_audit(
        db,
        action="resources.link_created",
        target_type="resource",
        actor_id=current_user.id,
        target_id=resource.id,
        details={"status": val_status},
        request=request,
    )
    await db.commit()
    await db.refresh(resource)
    return ResourceOut.model_validate(resource)


@router.post(
    "/upload",
    response_model=ResourceOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def upload_file_resource(
    request: Request,
    title: str = Form(..., min_length=3, max_length=180),
    course_name: str = Form(..., min_length=2, max_length=120),
    resource_type: ResourceType = Form(ResourceType.SLIDES),
    promotion_id: uuid.UUID | None = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(*UPLOAD_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> ResourceOut:
    """Téléverse un fichier pédagogique de manière sécurisée (Section 4.3 & Annexe C #7).

    Vérifie l'extension autorisée, la taille maximale, renomme en UUID et stocke hors racine web.
    """
    settings = get_settings()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    original_name = Path(file.filename or "document").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Type de fichier non autorisé ({ext or 'sans extension'}).",
        )

    content = await file.read(max_bytes + 1)
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Le fichier est vide.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Le fichier dépasse la taille maximale autorisée ({settings.max_upload_size_mb} Mo).",
        )

    if not content_matches_extension(content, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Le contenu du fichier ne correspond pas à son extension ({ext}).",
        )

    try:
        scan = await scan_bytes(content)
    except AntivirusUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="L'analyse antivirus est momentanément indisponible. Réessayez dans quelques minutes.",
        ) from None
    if not scan.clean:
        await record_audit(
            db,
            action="resources.upload_infected",
            target_type="resource",
            actor_id=current_user.id,
            details={"ext": ext, "signature": scan.signature},
            request=request,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fichier refusé : l'antivirus y a détecté un contenu malveillant.",
        )

    storage_dir = Path(settings.storage_local_path)
    storage_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    stored_path = storage_dir / stored_filename
    stored_path.write_bytes(content)

    val_status, validated_by = _initial_validation_status(current_user)
    resource = Resource(
        title=title.strip(),
        resource_type=resource_type.value,
        course_name=course_name.strip(),
        promotion_id=promotion_id,
        file_path=stored_filename,
        original_filename=original_name,
        mime_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        uploader_id=current_user.id,
        validation_status=val_status,
        validated_by=validated_by,
    )
    db.add(resource)
    await db.flush()

    await record_audit(
        db,
        action="resources.file_uploaded",
        target_type="resource",
        actor_id=current_user.id,
        target_id=resource.id,
        details={"ext": ext, "size": len(content), "status": val_status, "antivirus": not scan.skipped},
        request=request,
    )
    await db.commit()
    await db.refresh(resource)
    return ResourceOut.model_validate(resource)


@router.get("/{resource_id}/download")
async def download_resource(
    resource_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    """Téléchargement forcé sécurisé (Content-Disposition: attachment + nosniff)."""
    resource = (
        await db.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one_or_none()
    if resource is None or not resource.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier introuvable.")

    is_validator = current_user.has_role(RoleName.ADMIN) or current_user.has_role(RoleName.TEACHER)
    if (
        resource.validation_status != ValidationStatus.APPROVED.value
        and not is_validator
        and resource.uploader_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cette ressource n'a pas encore été validée.",
        )

    settings = get_settings()
    full_path = (Path(settings.storage_local_path) / resource.file_path).resolve()
    base_dir = Path(settings.storage_local_path).resolve()
    if not str(full_path).startswith(str(base_dir)) or not full_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier introuvable sur le stockage.")

    return FileResponse(
        path=full_path,
        filename=resource.original_filename or resource.file_path,
        media_type="application/octet-stream",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.patch(
    "/{resource_id}/validate",
    response_model=ResourceOut,
    dependencies=[Depends(verify_csrf)],
)
async def validate_resource(
    resource_id: uuid.UUID,
    payload: ResourceValidateRequest,
    request: Request,
    validator: User = Depends(require_roles(*VALIDATOR_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> ResourceOut:
    """Valide ou rejette une ressource soumise (enseignant ou administrateur — Section 4.2)."""
    resource = (
        await db.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one_or_none()
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ressource introuvable.")

    # Matrice RBAC : un enseignant ne valide que les ressources de ses cours ; l'administration valide tout
    if not validator.has_role(RoleName.ADMIN):
        taught = (await teaching_of(db, validator)).courses
        if normalize_label(resource.course_name) not in taught:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous ne pouvez valider que les ressources des cours que vous enseignez.",
            )

    resource.validation_status = payload.status.value
    resource.validated_by = validator.id

    await record_audit(
        db,
        action="resources.validated",
        target_type="resource",
        actor_id=validator.id,
        target_id=resource.id,
        details={"validation_status": payload.status.value},
        request=request,
    )
    await db.commit()
    await db.refresh(resource)
    return ResourceOut.model_validate(resource)
