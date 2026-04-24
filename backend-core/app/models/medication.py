from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_seq: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    drug_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(100), nullable=True)
    efficacy: Mapped[str | None] = mapped_column(Text, nullable=True)
    warning: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    users = relationship("UserMedication", back_populates="medication", cascade="all, delete-orphan")
