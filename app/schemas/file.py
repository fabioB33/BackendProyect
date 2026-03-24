import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class FileResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    nombre_original: str
    storage_path: str
    tipo: str
    texto_extraido: Optional[str] = None
    tamanio_bytes: int
    estado_extraccion: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FileListResponse(BaseModel):
    items: List[FileResponse]
    total: int
