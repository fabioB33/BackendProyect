import uuid
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class UsageTracking(Base):
    __tablename__ = "usage_tracking"

    __table_args__ = (
        UniqueConstraint("user_id", "periodo", name="uq_usage_user_periodo"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Formato "YYYY-MM", ej: "2026-03"
    periodo: Mapped[str] = mapped_column(String(7), nullable=False)
    generaciones_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tokens_consumidos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User", backref="usage_records")
