import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: str
    nombre: str
    supabase_id: str
    institucion: Optional[str] = None
    provincia: Optional[str] = None
    nivel_educativo: Optional[str] = None


class UserUpdate(BaseModel):
    nombre: Optional[str] = None
    institucion: Optional[str] = None
    provincia: Optional[str] = None
    nivel_educativo: Optional[str] = None


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    nombre: str
    institucion: Optional[str] = None
    provincia: Optional[str] = None
    nivel_educativo: Optional[str] = None
    plan: str
    supabase_id: str
    created_at: datetime

    model_config = {"from_attributes": True}
