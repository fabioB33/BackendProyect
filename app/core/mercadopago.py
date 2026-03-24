"""
Integración con MercadoPago para suscripciones Pro.
Documentación: https://www.mercadopago.com.ar/developers/es/docs/subscriptions
"""

import hashlib
import hmac
import httpx
from datetime import datetime, timedelta
from app.config import settings


MP_API_BASE = "https://api.mercadopago.com"


async def crear_suscripcion(
    payer_email: str,
    back_url: str,
) -> dict:
    """
    Crea una suscripción recurrente en MercadoPago.
    Retorna el objeto de preapproval con init_point para redirigir al usuario.
    """
    payload = {
        "preapproval_plan_id": settings.MP_PLAN_ID,
        "payer_email": payer_email,
        "back_url": back_url,
        "status": "pending",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{MP_API_BASE}/preapproval",
            json=payload,
            headers={
                "Authorization": f"Bearer {settings.MP_ACCESS_TOKEN}",
                "Content-Type": "application/json",
            },
        )
    resp.raise_for_status()
    return resp.json()


async def cancelar_suscripcion(mp_subscription_id: str) -> dict:
    """Cancela una suscripción activa en MercadoPago."""
    async with httpx.AsyncClient() as client:
        resp = await client.put(
            f"{MP_API_BASE}/preapproval/{mp_subscription_id}",
            json={"status": "cancelled"},
            headers={
                "Authorization": f"Bearer {settings.MP_ACCESS_TOKEN}",
                "Content-Type": "application/json",
            },
        )
    resp.raise_for_status()
    return resp.json()


async def obtener_suscripcion(mp_subscription_id: str) -> dict:
    """Obtiene el estado actual de una suscripción."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MP_API_BASE}/preapproval/{mp_subscription_id}",
            headers={"Authorization": f"Bearer {settings.MP_ACCESS_TOKEN}"},
        )
    resp.raise_for_status()
    return resp.json()


def validar_firma_webhook(payload_bytes: bytes, x_signature: str, x_request_id: str, data_id: str) -> bool:
    """
    Valida la firma HMAC del webhook de MercadoPago.
    Documentación: https://www.mercadopago.com.ar/developers/es/docs/your-integrations/notifications/webhooks

    La firma viene en el header x-signature con formato:
    "ts=<timestamp>,v1=<hash>"

    El manifest a firmar es: "id:<data.id>;request-id:<x-request-id>;ts:<ts>;"
    donde data.id es el campo data.id del body del webhook.
    """
    if not settings.MP_WEBHOOK_SECRET:
        return False

    try:
        parts = dict(item.split("=", 1) for item in x_signature.split(","))
        ts = parts.get("ts", "")
        v1 = parts.get("v1", "")
    except (ValueError, AttributeError):
        return False

    # El mensaje a firmar es: "id:<data.id>;request-id:<x-request-id>;ts:<ts>;"
    manifest = f"id:{data_id};request-id:{x_request_id};ts:{ts};"
    expected = hmac.new(
        settings.MP_WEBHOOK_SECRET.encode(),
        manifest.encode(),
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, v1)


def calcular_periodo_siguiente(desde: datetime | None = None) -> tuple[datetime, datetime]:
    """Calcula el inicio y fin del período de suscripción (mensual)."""
    inicio = desde or datetime.utcnow()
    fin = inicio + timedelta(days=30)
    return inicio, fin
