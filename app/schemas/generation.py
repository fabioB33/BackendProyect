import uuid
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field


class GenerationCreate(BaseModel):
    materia: str
    tema: str
    nivel: str
    config_json: Dict[str, Any] = {}
    archivos_fuente: List[str] = []


class PresentacionRequest(BaseModel):
    materia: str
    tema: str
    nivel: str
    dificultad: str = "medio"  # bajo / medio / dificil
    cantidad_slides: int = Field(default=10, ge=5, le=20)
    incluir_actividad_final: bool = True
    tono: str = "didáctico"
    archivos_fuente: List[str] = []
    instrucciones_extra: str = ""


class ActividadRequest(BaseModel):
    materia: str
    tema: str
    nivel: str
    dificultad: str = "medio"  # bajo / medio / dificil
    tipo_actividad: str
    cantidad_ejercicios: int = Field(default=5, ge=3, le=10)
    modalidad: str = "individual"  # "individual" / "grupal"
    archivos_fuente: List[str] = []
    instrucciones_extra: str = ""


class EvaluacionRequest(BaseModel):
    materia: str
    tema: str
    nivel: str
    cantidad_preguntas: int = Field(default=10, ge=5, le=20)
    tipos_preguntas: List[str] = ["opcion_multiple"]
    archivos_fuente: List[str] = []
    instrucciones_extra: str = ""


class CuestionarioRequest(BaseModel):
    materia: str
    tema: str
    nivel: str
    dificultad: str = "medio"
    plantilla_id: Optional[str] = None
    cantidad_preguntas: int = Field(default=10, ge=3, le=30)
    tipos_pregunta: List[str] = ["opcion_multiple"]
    tiempo_estimado: Optional[str] = None
    encabezado: Optional[Dict[str, str]] = None
    incluir_clave: bool = False
    archivos_fuente: List[str] = []
    instrucciones_extra: str = ""


class ExamenRequest(BaseModel):
    materia: str
    tema: str
    nivel: str
    dificultad: str = "medio"
    plantilla_id: Optional[str] = None
    cantidad_preguntas: int = Field(default=15, ge=5, le=30)
    tipos_pregunta: List[str] = ["opcion_multiple", "verdadero_falso", "desarrollo"]
    tiempo_estimado: Optional[str] = None
    encabezado: Optional[Dict[str, str]] = None
    incluir_clave: bool = True
    archivos_fuente: List[str] = []
    instrucciones_extra: str = ""


class AdaptarTextoRequest(BaseModel):
    nivel_destino: str
    texto_original: str = Field(..., max_length=50000)
    instrucciones_extra: str = ""


class GenerationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    tipo: str
    materia: str
    tema: str
    nivel: str
    config_json: Dict[str, Any]
    archivos_fuente: List[str]
    resultado_json: Optional[Dict[str, Any]] = None
    archivo_output_path: Optional[str] = None
    estado: str
    celery_task_id: Optional[str] = None
    error_mensaje: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StatusResponse(BaseModel):
    id: uuid.UUID
    estado: str
    celery_task_id: Optional[str] = None
    error_mensaje: Optional[str] = None
