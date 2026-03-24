import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class File(Base):
    __tablename__ = "files"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nombre_original: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    tipo: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # pdf / docx / imagen / texto
    texto_extraido: Mapped[str | None] = mapped_column(Text, nullable=True)
    tamanio_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    estado_extraccion: Mapped[str] = mapped_column(
        String(20), default="pendiente", nullable=False
    )  # pendiente / procesando / completado / error
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    user = relationship("User", backref="files")
