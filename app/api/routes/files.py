import uuid
import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File as FastAPIFile, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.file import File
from app.schemas.file import FileResponse, FileListResponse
from app.core.storage import storage
from app.core.security import security_service
from app.config import settings

router = APIRouter(prefix="/files", tags=["files"])

ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/msword": "doc",
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
    "text/plain": "txt",
}

ALLOWED_EXTENSIONS = {"pdf", "docx", "doc", "png", "jpg", "jpeg", "webp", "txt"}


def _get_tipo(filename: str, content_type: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in ALLOWED_EXTENSIONS:
        return ext
    mapped = ALLOWED_TYPES.get(content_type)
    if mapped:
        return mapped
    raise HTTPException(
        status_code=400,
        detail=f"Tipo de archivo no permitido. Formatos aceptados: {', '.join(ALLOWED_EXTENSIONS)}",
    )


@router.post("/upload", response_model=FileResponse, status_code=201)
async def upload_file(
    request: Request,
    file: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "upload")

    # Validate file type
    tipo = _get_tipo(file.filename or "unknown", file.content_type or "")

    # Read file content
    file_bytes = await file.read()

    # Validate file size
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"El archivo excede el tamaño máximo permitido de {settings.MAX_FILE_SIZE_MB} MB",
        )

    # Generate storage path
    file_id = uuid.uuid4()
    extension = tipo
    storage_path = f"users/{current_user.id}/files/{file_id}.{extension}"

    # Determine content type
    content_type_map = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "doc": "application/msword",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "txt": "text/plain",
    }
    content_type = content_type_map.get(tipo, "application/octet-stream")

    # Upload to storage
    storage().upload_file(file_bytes, storage_path, content_type)

    # Create DB record
    db_file = File(
        id=file_id,
        user_id=current_user.id,
        nombre_original=file.filename or "archivo_sin_nombre",
        storage_path=storage_path,
        tipo=tipo,
        tamanio_bytes=len(file_bytes),
        estado_extraccion="pendiente",
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    # Trigger text extraction task
    from app.tasks.generate_task import extraer_texto_archivo
    task = extraer_texto_archivo.delay(str(db_file.id))

    # Update celery task reference (reuse estado field workflow)
    db_file.estado_extraccion = "procesando"
    db.commit()
    db.refresh(db_file)

    return db_file


@router.get("", response_model=FileListResponse)
def list_files(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(File).filter(File.user_id == current_user.id)
    total = query.count()
    items = query.order_by(File.created_at.desc()).offset(skip).limit(limit).all()
    return FileListResponse(items=items, total=total)


@router.get("/{file_id}", response_model=FileResponse)
def get_file(
    file_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_file = db.query(File).filter(File.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    if db_file.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para acceder a este archivo")
    return db_file


@router.delete("/{file_id}", status_code=204)
def delete_file(
    file_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_file = db.query(File).filter(File.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    if db_file.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para eliminar este archivo")

    # Delete from storage
    try:
        storage().delete_file(db_file.storage_path)
    except Exception:
        pass  # Log but don't fail if storage delete fails

    db.delete(db_file)
    db.commit()
