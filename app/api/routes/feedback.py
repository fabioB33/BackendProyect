import logging
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/feedback", tags=["feedback"])


class FeedbackPayload(BaseModel):
    tipo: str = "General"
    mensaje: str
    email: Optional[str] = None


@router.post("", status_code=201)
def enviar_feedback(payload: FeedbackPayload):
    """Recibe feedback de usuarios. Guarda en logs; en producción se puede reenviar por email."""
    logger.info(
        "FEEDBACK | tipo=%s | email=%s | mensaje=%s",
        payload.tipo,
        payload.email or "anónimo",
        payload.mensaje[:200],
    )
    return {"status": "received"}
