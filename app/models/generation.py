import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, ForeignKey, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Generation(Base):
    __tablename__ = "generations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tipo: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # presentacion / cuestionario / examen / actividad / texto_adaptado
    materia: Mapped[str] = mapped_column(String(100), nullable=False)
    tema: Mapped[str] = mapped_column(String(255), nullable=False)
    nivel: Mapped[str] = mapped_column(String(100), nullable=False)
    dificultad: Mapped[str] = mapped_column(String(20), default="medio", nullable=False)  # bajo / medio / dificil
    plantilla_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    plan_al_generar: Mapped[str] = mapped_column(String(20), default="free", nullable=False)
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    archivos_fuente: Mapped[list] = mapped_column(
        JSON, nullable=False, default=list
    )  # list of file UUIDs as strings
    resultado_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    archivo_output_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    estado: Mapped[str] = mapped_column(
        String(20), default="pendiente", nullable=False
    )  # pendiente / procesando / completado / error
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_mensaje: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User", backref="generations")
