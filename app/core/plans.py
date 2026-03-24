"""
Define los límites y permisos por plan.
Toda validación de plan se hace en el backend — nunca confiar en el frontend.
"""

from dataclasses import dataclass
from fastapi import HTTPException
from datetime import datetime


@dataclass
class PlanLimits:
    generaciones_por_mes: int          # -1 = ilimitado
    max_slides: int
    max_preguntas: int
    max_ejercicios: int
    dificultades_permitidas: set[str]
    tipos_generacion_permitidos: set[str]
    puede_usar_plantillas_pro: bool
    puede_editar_inline: bool
    puede_regenerar: bool
    puede_exportar_pdf: bool
    max_archivos_por_generacion: int
    max_file_size_mb: int


PLAN_LIMITS: dict[str, PlanLimits] = {
    "free": PlanLimits(
        generaciones_por_mes=2,
        max_slides=10,
        max_preguntas=10,
        max_ejercicios=5,
        dificultades_permitidas={"bajo", "medio"},
        tipos_generacion_permitidos={"presentacion", "cuestionario", "actividad"},
        puede_usar_plantillas_pro=False,
        puede_editar_inline=False,
        puede_regenerar=False,
        puede_exportar_pdf=False,
        max_archivos_por_generacion=2,
        max_file_size_mb=10,
    ),
    "pro": PlanLimits(
        generaciones_por_mes=-1,
        max_slides=20,
        max_preguntas=30,
        max_ejercicios=10,
        dificultades_permitidas={"bajo", "medio", "dificil"},
        tipos_generacion_permitidos={
            "presentacion", "cuestionario", "examen",
            "actividad", "texto_adaptado",
        },
        puede_usar_plantillas_pro=True,
        puede_editar_inline=True,
        puede_regenerar=True,
        puede_exportar_pdf=True,
        max_archivos_por_generacion=10,
        max_file_size_mb=50,
    ),
}


def get_limits(plan: str) -> PlanLimits:
    return PLAN_LIMITS.get(plan, PLAN_LIMITS["free"])


def get_user_plan(user) -> str:
    """Devuelve el plan efectivo del usuario, revirtiendo a 'free' si expiró."""
    if user.plan == "pro":
        if user.plan_expires_at and user.plan_expires_at < datetime.utcnow():
            return "free"
        return "pro"
    return "free"


def validar_tipo_generacion(tipo: str, plan: str) -> None:
    limits = get_limits(plan)
    if tipo not in limits.tipos_generacion_permitidos:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "type_locked",
                "message": f"El tipo '{tipo}' está disponible solo en el plan Pro.",
                "upgrade_required": True,
            },
        )


def validar_dificultad(dificultad: str, plan: str) -> None:
    limits = get_limits(plan)
    if dificultad not in limits.dificultades_permitidas:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "difficulty_locked",
                "message": "El nivel de dificultad 'difícil' está disponible solo en el plan Pro.",
                "upgrade_required": True,
            },
        )


def validar_cantidad_preguntas(cantidad: int, plan: str) -> None:
    limits = get_limits(plan)
    if cantidad > limits.max_preguntas:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "question_limit",
                "message": f"Tu plan permite hasta {limits.max_preguntas} preguntas. "
                           f"Actualizá a Pro para llegar a 30.",
            },
        )


def validar_cantidad_slides(cantidad: int, plan: str) -> None:
    limits = get_limits(plan)
    if cantidad > limits.max_slides:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "slides_limit",
                "message": f"Tu plan permite hasta {limits.max_slides} diapositivas.",
            },
        )


def validar_plantilla(plantilla_id: str | None, plan: str, templates_registry: dict) -> None:
    if not plantilla_id:
        return
    plantilla = templates_registry.get(plantilla_id)
    if not plantilla:
        raise HTTPException(status_code=404, detail="Plantilla no encontrada")
    if plantilla.get("plan_minimo") == "pro" and plan != "pro":
        raise HTTPException(
            status_code=403,
            detail={
                "error": "template_locked",
                "message": f"La plantilla '{plantilla['nombre']}' es exclusiva del plan Pro.",
                "upgrade_required": True,
            },
        )


def validar_limite_mensual(user_id, periodo: str, count: int, plan: str) -> None:
    limits = get_limits(plan)
    if limits.generaciones_por_mes == -1:
        return
    if count >= limits.generaciones_por_mes:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "monthly_limit",
                "message": f"Alcanzaste el límite de {limits.generaciones_por_mes} generaciones "
                           f"gratuitas este mes. Actualizá a Pro para generaciones ilimitadas.",
                "upgrade_required": True,
            },
        )
