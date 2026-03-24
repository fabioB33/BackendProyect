import uuid
import hmac
import hashlib
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.subscription import Subscription
from app.models.usage import UsageTracking
from app.core.plans import get_limits, get_user_plan
from app.core import mercadopago as mp
from app.config import settings

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get("")
def listar_planes():
    """Retorna la descripción de cada plan con sus límites."""
    return {
        "planes": [
            {
                "id": "free",
                "nombre": "Gratuito",
                "precio": 0,
                "moneda": "ARS",
                "generaciones_por_mes": 2,
                "max_slides": 10,
                "max_preguntas": 10,
                "dificultades": ["bajo", "medio"],
                "tipos": ["presentacion", "cuestionario", "actividad"],
                "features": [
                    "2 generaciones por mes",
                    "Hasta 10 diapositivas",
                    "Hasta 10 preguntas",
                    "Dificultad: bajo y medio",
                    "Descarga en Word",
                    "3 plantillas gratuitas",
                ],
            },
            {
                "id": "pro",
                "nombre": "Pro",
                "precio": settings.MP_PLAN_PRO_AMOUNT,
                "moneda": settings.MP_PLAN_PRO_CURRENCY,
                "generaciones_por_mes": -1,
                "max_slides": 20,
                "max_preguntas": 30,
                "dificultades": ["bajo", "medio", "dificil"],
                "tipos": ["presentacion", "cuestionario", "examen", "actividad", "texto_adaptado"],
                "features": [
                    "Generaciones ilimitadas",
                    "Hasta 20 diapositivas",
                    "Hasta 30 preguntas",
                    "Dificultad difícil",
                    "Exámenes formales",
                    "Adaptar textos",
                    "Exportar a PDF y Word",
                    "6 plantillas (3 exclusivas Pro)",
                    "Editor inline",
                    "Regenerar contenido",
                ],
            },
        ]
    }


@router.get("/usage")
def obtener_uso(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retorna el uso del mes actual del usuario."""
    periodo = datetime.utcnow().strftime("%Y-%m")
    usage = (
        db.query(UsageTracking)
        .filter(UsageTracking.user_id == current_user.id, UsageTracking.periodo == periodo)
        .first()
    )
    plan = get_user_plan(current_user)
    limits = get_limits(plan)
    count = usage.generaciones_count if usage else 0

    return {
        "periodo": periodo,
        "generaciones_usadas": count,
        "generaciones_limite": limits.generaciones_por_mes,  # -1 = ilimitado
        "plan": plan,
        "plan_expires_at": current_user.plan_expires_at.isoformat() if current_user.plan_expires_at else None,
    }


class SubscribeRequest(BaseModel):
    back_url: str


@router.post("/subscribe")
async def suscribirse(
    body: SubscribeRequest,
    current_user: User = Depends(get_current_user),
):
    """Crea una suscripción en MercadoPago y retorna la URL de pago."""
    if not settings.MP_ACCESS_TOKEN:
        raise HTTPException(status_code=503, detail="El sistema de pagos no está configurado aún")
    try:
        result = await mp.crear_suscripcion(
            payer_email=current_user.email,
            back_url=body.back_url,
        )
        return {"init_point": result.get("init_point"), "id": result.get("id")}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al crear la suscripción: {str(e)}")


@router.post("/cancel")
async def cancelar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancela la suscripción activa del usuario."""
    sub = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == current_user.id,
            Subscription.status == "authorized",
        )
        .first()
    )
    if not sub:
        raise HTTPException(status_code=404, detail="No tenés una suscripción activa")
    try:
        await mp.cancelar_suscripcion(sub.mp_subscription_id)
        sub.status = "cancelled"
        current_user.plan = "free"
        current_user.plan_expires_at = None
        db.commit()
        return {"message": "Suscripción cancelada correctamente"}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al cancelar: {str(e)}")


@router.post("/webhooks/mercadopago")
async def webhook_mercadopago(
    request: Request,
    db: Session = Depends(get_db),
    x_signature: str = Header(default=""),
    x_request_id: str = Header(default=""),
):
    """
    Webhook de MercadoPago para eventos de suscripción.
    Valida la firma HMAC antes de procesar.
    """
    body_bytes = await request.body()

    import json
    try:
        data = json.loads(body_bytes)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Payload inválido")

    # Validar firma — necesita data_id del body para construir el manifest
    if settings.MP_WEBHOOK_SECRET:
        data_id = str(data.get("data", {}).get("id", ""))
        if not mp.validar_firma_webhook(body_bytes, x_signature, x_request_id, data_id):
            raise HTTPException(status_code=401, detail="Firma de webhook inválida")

    action = data.get("action", "")
    resource_id = data.get("data", {}).get("id", "")

    if not resource_id:
        return {"status": "ignored"}

    # Obtener datos actualizados de MP
    try:
        mp_data = await mp.obtener_suscripcion(resource_id)
    except Exception:
        return {"status": "error_fetching"}

    mp_status = mp_data.get("status", "")
    payer_email = mp_data.get("payer_email", "")

    # Buscar usuario por email
    user = db.query(User).filter(User.email == payer_email).first()
    if not user:
        return {"status": "user_not_found"}

    # Buscar o crear suscripción
    sub = db.query(Subscription).filter(Subscription.mp_subscription_id == resource_id).first()
    if not sub:
        sub = Subscription(
            user_id=user.id,
            mp_subscription_id=resource_id,
            mp_payer_id=str(mp_data.get("payer_id", "")),
            amount=mp_data.get("auto_recurring", {}).get("transaction_amount", 0),
            currency=mp_data.get("auto_recurring", {}).get("currency_id", "ARS"),
            status=mp_status,
        )
        db.add(sub)
    else:
        sub.status = mp_status

    # Actualizar plan del usuario según estado
    if mp_status == "authorized":
        user.plan = "pro"
        inicio, fin = mp.calcular_periodo_siguiente()
        sub.current_period_start = inicio
        sub.current_period_end = fin
        user.plan_expires_at = fin
    elif mp_status in ("cancelled", "paused"):
        user.plan = "free"
        user.plan_expires_at = None

    db.commit()
    return {"status": "processed"}
