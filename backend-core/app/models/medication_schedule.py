from datetime import datetime, time

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Time, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MedicationSchedule(Base):
    __tablename__ = "medication_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_medication_id: Mapped[int] = mapped_column(
        ForeignKey("user_medications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    time_of_day: Mapped[str | None] = mapped_column(String(30), nullable=True)
    scheduled_time: Mapped[time] = mapped_column(Time, nullable=False)
    meal_timing: Mapped[str | None] = mapped_column(String(30), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    alarm_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user_medication = relationship("UserMedication", back_populates="schedules")
    logs = relationship("MedicationLog", back_populates="schedule", cascade="all, delete-orphan")
