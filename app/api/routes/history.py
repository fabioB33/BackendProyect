import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.generation import Generation
from app.schemas.generation import GenerationResponse
from app.core.plans import get_user_plan, get_limits

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=dict)
def list_history(
    tipo: Optional[str] = Query(default=None),
    materia: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Generation).filter(Generation.user_id == current_user.id)

    if tipo:
        query = query.filter(Generation.tipo == tipo)
    if materia:
        query = query.filter(Generation.materia.ilike(f"%{materia}%"))

    total = query.count()
    items = query.order_by(Generation.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "items": [GenerationResponse.model_validate(item) for item in items],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/{generation_id}", response_model=GenerationResponse)
def get_generation(
    generation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    gen = db.query(Generation).filter(Generation.id == generation_id).first()
    if not gen:
        raise HTTPException(status_code=404, detail="Generación no encontrada")
    if gen.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para ver esta generación")
    return gen


@router.post("/{generation_id}/regenerar", status_code=202)
def regenerar(
    generation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Plan validation — only Pro users can regenerate
    plan = get_user_plan(current_user)
    limits = get_limits(plan)
    if not limits.puede_regenerar:
        raise HTTPException(
            status_code=403,
            detail={"error": "feature_locked", "message": "Regenerar está disponible solo en el plan Pro.", "upgrade_required": True},
        )

    original = db.query(Generation).filter(Generation.id == generation_id).first()
    if not original:
        raise HTTPException(status_code=404, detail="Generación no encontrada")
    if original.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para regenerar esta generación")

    # Clone the generation
    new_gen = Generation(
        user_id=current_user.id,
        tipo=original.tipo,
        materia=original.materia,
        tema=original.tema,
        nivel=original.nivel,
        config_json=original.config_json,
        archivos_fuente=original.archivos_fuente,
        estado="pendiente",
    )
    db.add(new_gen)
    db.commit()
    db.refresh(new_gen)

    from app.tasks.generate_task import generar_contenido
    task = generar_contenido.delay(str(new_gen.id))
    new_gen.celery_task_id = task.id
    new_gen.estado = "procesando"
    db.commit()

    return {"generation_id": str(new_gen.id), "estado": new_gen.estado}


@router.delete("/{generation_id}", status_code=204)
def delete_generation(
    generation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    gen = db.query(Generation).filter(Generation.id == generation_id).first()
    if not gen:
        raise HTTPException(status_code=404, detail="Generación no encontrada")
    if gen.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para eliminar esta generación")

    # Optionally delete output file from storage
    if gen.archivo_output_path:
        try:
            from app.core.storage import storage
            storage().delete_file(gen.archivo_output_path)
        except Exception:
            pass

    db.delete(gen)
    db.commit()
