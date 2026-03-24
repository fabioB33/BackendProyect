import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.generation import Generation
from app.models.file import File
from app.models.usage import UsageTracking
from app.schemas.generation import (
    PresentacionRequest,
    ActividadRequest,
    EvaluacionRequest,
    CuestionarioRequest,
    ExamenRequest,
    AdaptarTextoRequest,
    GenerationResponse,
    StatusResponse,
)
from app.core.storage import storage
from app.core.plans import (
    get_user_plan,
    get_limits,
    validar_tipo_generacion,
    validar_dificultad,
    validar_cantidad_preguntas,
    validar_cantidad_slides,
    validar_plantilla,
    validar_limite_mensual,
)
from app.core.templates import TEMPLATES
from app.core.security import security_service

router = APIRouter(prefix="/generate", tags=["generate"])


def _incrementar_uso(user_id: uuid.UUID, db: Session) -> None:
    """
    Incrementa el contador de generaciones del mes actual de forma atómica.
    Usa INSERT ... ON CONFLICT DO UPDATE para evitar race conditions.
    """
    periodo = datetime.utcnow().strftime("%Y-%m")
    stmt = (
        pg_insert(UsageTracking)
        .values(
            user_id=user_id,
            periodo=periodo,
            generaciones_count=1,
            tokens_consumidos=0,
        )
        .on_conflict_do_update(
            constraint="uq_usage_user_periodo",
            set_={"generaciones_count": UsageTracking.generaciones_count + 1},
        )
    )
    db.execute(stmt)
    db.commit()


def _get_uso_mes(user_id: uuid.UUID, db: Session) -> int:
    periodo = datetime.utcnow().strftime("%Y-%m")
    usage = (
        db.query(UsageTracking)
        .filter(UsageTracking.user_id == user_id, UsageTracking.periodo == periodo)
        .first()
    )
    return usage.generaciones_count if usage else 0


def _lanzar_tarea(tipo: str, gen: Generation, plan: str, db: Session) -> None:
    from app.tasks.generate_task import generar_contenido
    task = generar_contenido.delay(str(gen.id))
    gen.celery_task_id = task.id
    gen.estado = "procesando"
    gen.plan_al_generar = plan
    db.commit()


def _validate_files(archivos: list, user_id: uuid.UUID, db: Session, plan: str = "free") -> None:
    limits = get_limits(plan)
    if len(archivos) > limits.max_archivos_por_generacion:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "files_limit",
                "message": f"Tu plan permite hasta {limits.max_archivos_por_generacion} archivos "
                           f"por generación. Actualizá a Pro para usar hasta 10.",
            },
        )
    for file_id_str in archivos:
        try:
            file_id = uuid.UUID(file_id_str)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"ID de archivo inválido: {file_id_str}")
        db_file = db.query(File).filter(File.id == file_id).first()
        if not db_file:
            raise HTTPException(status_code=404, detail=f"Archivo {file_id_str} no encontrado")
        if db_file.user_id != user_id:
            raise HTTPException(status_code=403, detail=f"No tenés permiso para usar el archivo {file_id_str}")


@router.post("/presentacion", status_code=202)
def crear_presentacion(
    request: Request,
    req: PresentacionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "generate")
    plan = get_user_plan(current_user)
    validar_limite_mensual(current_user.id, datetime.utcnow().strftime("%Y-%m"), _get_uso_mes(current_user.id, db), plan)
    validar_cantidad_slides(req.cantidad_slides, plan)
    validar_dificultad(req.dificultad, plan)
    _validate_files(req.archivos_fuente, current_user.id, db, plan)

    gen = Generation(
        user_id=current_user.id,
        tipo="presentacion",
        materia=req.materia,
        tema=req.tema,
        nivel=req.nivel,
        dificultad=req.dificultad,
        config_json={
            "cantidad_slides": req.cantidad_slides,
            "incluir_actividad_final": req.incluir_actividad_final,
            "tono": req.tono,
            "instrucciones_extra": req.instrucciones_extra,
        },
        archivos_fuente=req.archivos_fuente,
        estado="pendiente",
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    _lanzar_tarea("presentacion", gen, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(gen.id), "estado": gen.estado}


@router.post("/actividad", status_code=202)
def crear_actividad(
    request: Request,
    req: ActividadRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "generate")
    plan = get_user_plan(current_user)
    validar_limite_mensual(current_user.id, datetime.utcnow().strftime("%Y-%m"), _get_uso_mes(current_user.id, db), plan)
    validar_dificultad(req.dificultad, plan)
    _validate_files(req.archivos_fuente, current_user.id, db, plan)

    gen = Generation(
        user_id=current_user.id,
        tipo="actividad",
        materia=req.materia,
        tema=req.tema,
        nivel=req.nivel,
        dificultad=req.dificultad,
        config_json={
            "tipo_actividad": req.tipo_actividad,
            "cantidad_ejercicios": req.cantidad_ejercicios,
            "modalidad": req.modalidad,
            "instrucciones_extra": req.instrucciones_extra,
        },
        archivos_fuente=req.archivos_fuente,
        estado="pendiente",
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    _lanzar_tarea("actividad", gen, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(gen.id), "estado": gen.estado}


@router.post("/evaluacion", status_code=202)
def crear_evaluacion(
    request: Request,
    req: EvaluacionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "generate")
    plan = get_user_plan(current_user)
    validar_limite_mensual(current_user.id, datetime.utcnow().strftime("%Y-%m"), _get_uso_mes(current_user.id, db), plan)
    validar_cantidad_preguntas(req.cantidad_preguntas, plan)
    _validate_files(req.archivos_fuente, current_user.id, db, plan)

    gen = Generation(
        user_id=current_user.id,
        tipo="evaluacion",
        materia=req.materia,
        tema=req.tema,
        nivel=req.nivel,
        dificultad="medio",
        config_json={
            "cantidad_preguntas": req.cantidad_preguntas,
            "tipos_preguntas": req.tipos_preguntas,
            "instrucciones_extra": req.instrucciones_extra,
        },
        archivos_fuente=req.archivos_fuente,
        estado="pendiente",
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    _lanzar_tarea("evaluacion", gen, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(gen.id), "estado": gen.estado}


@router.post("/cuestionario", status_code=202)
def crear_cuestionario(
    request: Request,
    req: CuestionarioRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "generate")
    plan = get_user_plan(current_user)
    validar_limite_mensual(current_user.id, datetime.utcnow().strftime("%Y-%m"), _get_uso_mes(current_user.id, db), plan)
    validar_dificultad(req.dificultad, plan)
    validar_cantidad_preguntas(req.cantidad_preguntas, plan)
    validar_plantilla(req.plantilla_id, plan, TEMPLATES)
    _validate_files(req.archivos_fuente, current_user.id, db, plan)

    gen = Generation(
        user_id=current_user.id,
        tipo="cuestionario",
        materia=req.materia,
        tema=req.tema,
        nivel=req.nivel,
        dificultad=req.dificultad,
        plantilla_id=req.plantilla_id,
        config_json={
            "cantidad_preguntas": req.cantidad_preguntas,
            "tipos_pregunta": req.tipos_pregunta,
            "tiempo_estimado": req.tiempo_estimado,
            "encabezado": req.encabezado,
            "incluir_clave": req.incluir_clave,
            "instrucciones_extra": req.instrucciones_extra,
        },
        archivos_fuente=req.archivos_fuente,
        estado="pendiente",
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    _lanzar_tarea("cuestionario", gen, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(gen.id), "estado": gen.estado}


@router.post("/examen", status_code=202)
def crear_examen(
    request: Request,
    req: ExamenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "generate")
    plan = get_user_plan(current_user)
    validar_tipo_generacion("examen", plan)
    validar_limite_mensual(current_user.id, datetime.utcnow().strftime("%Y-%m"), _get_uso_mes(current_user.id, db), plan)
    validar_dificultad(req.dificultad, plan)
    validar_cantidad_preguntas(req.cantidad_preguntas, plan)
    validar_plantilla(req.plantilla_id, plan, TEMPLATES)
    _validate_files(req.archivos_fuente, current_user.id, db, plan)

    gen = Generation(
        user_id=current_user.id,
        tipo="examen",
        materia=req.materia,
        tema=req.tema,
        nivel=req.nivel,
        dificultad=req.dificultad,
        plantilla_id=req.plantilla_id,
        config_json={
            "cantidad_preguntas": req.cantidad_preguntas,
            "tipos_pregunta": req.tipos_pregunta,
            "tiempo_estimado": req.tiempo_estimado,
            "encabezado": req.encabezado,
            "incluir_clave": req.incluir_clave,
            "instrucciones_extra": req.instrucciones_extra,
        },
        archivos_fuente=req.archivos_fuente,
        estado="pendiente",
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    _lanzar_tarea("examen", gen, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(gen.id), "estado": gen.estado}


@router.post("/adaptar-texto", status_code=202)
def adaptar_texto(
    request: Request,
    req: AdaptarTextoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    security_service.enforce_rate_limit(str(current_user.id), "generate")
    plan = get_user_plan(current_user)
    validar_tipo_generacion("texto_adaptado", plan)
    validar_limite_mensual(current_user.id, datetime.utcnow().strftime("%Y-%m"), _get_uso_mes(current_user.id, db), plan)

    gen = Generation(
        user_id=current_user.id,
        tipo="texto_adaptado",
        materia="Adaptación de texto",
        tema=req.nivel_destino,
        nivel=req.nivel_destino,
        dificultad="medio",
        config_json={
            "nivel_destino": req.nivel_destino,
            "texto_original": req.texto_original,
            "instrucciones_extra": req.instrucciones_extra,
        },
        archivos_fuente=[],
        estado="pendiente",
    )
    db.add(gen)
    db.commit()
    db.refresh(gen)
    _lanzar_tarea("texto_adaptado", gen, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(gen.id), "estado": gen.estado}


@router.post("/{generation_id}/regenerar", status_code=202)
def regenerar(
    generation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    plan = get_user_plan(current_user)
    limits = get_limits(plan)
    if not limits.puede_regenerar:
        raise HTTPException(
            status_code=403,
            detail={"error": "feature_locked", "message": "Regenerar está disponible solo en el plan Pro.", "upgrade_required": True},
        )

    gen_original = db.query(Generation).filter(Generation.id == generation_id).first()
    if not gen_original:
        raise HTTPException(status_code=404, detail="Generación no encontrada")
    if gen_original.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para regenerar esta generación")

    nueva = Generation(
        user_id=current_user.id,
        tipo=gen_original.tipo,
        materia=gen_original.materia,
        tema=gen_original.tema,
        nivel=gen_original.nivel,
        dificultad=gen_original.dificultad,
        plantilla_id=gen_original.plantilla_id,
        config_json=gen_original.config_json,
        archivos_fuente=gen_original.archivos_fuente,
        estado="pendiente",
    )
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    _lanzar_tarea(nueva.tipo, nueva, plan, db)
    _incrementar_uso(current_user.id, db)
    return {"generation_id": str(nueva.id), "estado": nueva.estado}


@router.get("/{generation_id}/status", response_model=StatusResponse)
def get_status(
    generation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    gen = db.query(Generation).filter(Generation.id == generation_id).first()
    if not gen:
        raise HTTPException(status_code=404, detail="Generación no encontrada")
    if gen.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para ver esta generación")
    return StatusResponse(
        id=gen.id,
        estado=gen.estado,
        celery_task_id=gen.celery_task_id,
        error_mensaje=gen.error_mensaje,
    )


@router.get("/{generation_id}/download")
def download_generation(
    generation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    gen = db.query(Generation).filter(Generation.id == generation_id).first()
    if not gen:
        raise HTTPException(status_code=404, detail="Generación no encontrada")
    if gen.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tenés permiso para descargar este archivo")
    if gen.estado != "completado":
        raise HTTPException(
            status_code=400,
            detail=f"La generación no está completada. Estado actual: {gen.estado}",
        )
    if not gen.archivo_output_path:
        raise HTTPException(status_code=404, detail="No se encontró el archivo de salida")

    presigned_url = storage().get_presigned_url(gen.archivo_output_path, expiry=3600)
    return {"url": presigned_url}
