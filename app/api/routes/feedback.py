import logging
from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import Optional
from app.core.security import security_service, get_client_ip

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/feedback", tags=["feedback"])


class FeedbackPayload(BaseModel):
    tipo: str = "General"
    mensaje: str
    email: Optional[str] = None


@router.post("", status_code=201)
def enviar_feedback(request: Request, payload: FeedbackPayload):
    """Recibe feedback de usuarios. Rate limitado por IP."""
    ip = get_client_ip(request)
    security_service.enforce_rate_limit(ip, "auth_ip")  # 15/min por IP

    logger.info(
        "FEEDBACK | tipo=%s | ip=%s | email=%s | mensaje=%s",
        payload.tipo,
        ip,
        payload.email or "anónimo",
        payload.mensaje[:200],
    )
    return {"status": "received"}
