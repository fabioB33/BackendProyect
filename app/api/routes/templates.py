from fastapi import APIRouter, Depends
from app.api.deps import get_current_user
from app.models.user import User
from app.core.templates import list_templates, get_template, TEMPLATES
from app.core.plans import get_user_plan
from fastapi import HTTPException

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("")
def listar_templates(current_user: User = Depends(get_current_user)):
    plan = get_user_plan(current_user)
    return {"items": list_templates(plan)}


@router.get("/{template_id}")
def obtener_template(
    template_id: str,
    current_user: User = Depends(get_current_user),
):
    t = get_template(template_id)
    if not t:
        raise HTTPException(status_code=404, detail="Plantilla no encontrada")
    plan = get_user_plan(current_user)
    return {**t, "locked": t["plan_minimo"] == "pro" and plan != "pro"}


@router.get("/{template_id}/preview")
def preview_template(
    template_id: str,
    current_user: User = Depends(get_current_user),
):
    t = get_template(template_id)
    if not t:
        raise HTTPException(status_code=404, detail="Plantilla no encontrada")
    return {
        "nombre": t["nombre"],
        "preview_ejemplo": t["preview_ejemplo"],
        "estructura": t["estructura"],
    }
