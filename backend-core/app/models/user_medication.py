from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserMedication(Base):
    __tablename__ = "user_medications"
    __table_args__ = (UniqueConstraint("user_id", "medication_id", name="uq_user_medication"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    medication_id: Mapped[int] = mapped_column(ForeignKey("medications.id", ondelete="CASCADE"), nullable=False)
    dosage: Mapped[str | None] = mapped_column(String(50), nullable=True)
    frequency: Mapped[str | None] = mapped_column(String(50), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    user = relationship("User", back_populates="medications")
    medication = relationship("Medication", back_populates="users")
    schedules = relationship("MedicationSchedule", back_populates="user_medication", cascade="all, delete-orphan")
    logs = relationship("MedicationLog", back_populates="user_medication", cascade="all, delete-orphan")
