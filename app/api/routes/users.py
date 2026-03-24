from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user


@router.put("/me", response_model=UserResponse)
def update_me(
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if data.nombre is not None:
        current_user.nombre = data.nombre
    if data.institucion is not None:
        current_user.institucion = data.institucion
    if data.provincia is not None:
        current_user.provincia = data.provincia
    if data.nivel_educativo is not None:
        current_user.nivel_educativo = data.nivel_educativo

    db.commit()
    db.refresh(current_user)
    return current_user
