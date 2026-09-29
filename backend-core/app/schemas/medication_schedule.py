from datetime import date, datetime, time
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from app.schemas.user_medication import UserMedicationDetailRead


MedicationLogStatus = Literal["scheduled", "taken", "missed", "skipped"]


def validate_alarm_time(value: time) -> time:
    # Mobile reminders use Asia/Seoul wall-clock time at minute precision.
    if value.tzinfo is not None or value.second or value.microsecond:
        raise ValueError("Use a local HH:MM or HH:MM:00 time without a timezone offset.")
    return value


AlarmTime = Annotated[time, AfterValidator(validate_alarm_time)]


class MedicationScheduleCreate(BaseModel):
    user_medication_id: int
    time_of_day: str | None = Field(default=None, max_length=30)
    scheduled_time: AlarmTime
    meal_timing: str | None = Field(default=None, max_length=30)
    enabled: bool = True
    alarm_enabled: bool = True


class MedicationScheduleUpdate(BaseModel):
    time_of_day: str | None = Field(default=None, max_length=30)
    scheduled_time: AlarmTime | None = None
    meal_timing: str | None = Field(default=None, max_length=30)
    enabled: bool | None = None
    alarm_enabled: bool | None = None

    @field_validator("scheduled_time", "enabled", "alarm_enabled")
    @classmethod
    def reject_explicit_null(cls, value):
        if value is None:
            raise ValueError("This field cannot be null; omit it to keep the existing value.")
        return value


class MedicationScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_medication_id: int
    time_of_day: str | None
    scheduled_time: time
    meal_timing: str | None
    enabled: bool
    alarm_enabled: bool
    created_at: datetime


class MedicationScheduleDetailRead(MedicationScheduleRead):
    user_medication: UserMedicationDetailRead


class MedicationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_medication_id: int
    schedule_id: int
    scheduled_at: datetime
    taken_at: datetime | None
    status: MedicationLogStatus
    created_at: datetime
    updated_at: datetime


class MedicationLogStatusUpdate(BaseModel):
    status: MedicationLogStatus
    taken_at: datetime | None = None


class TodayMedicationRead(BaseModel):
    schedule: MedicationScheduleDetailRead
    log: MedicationLogRead | None = None
    target_date: date
    scheduled_at: datetime
    status: MedicationLogStatus


class MedicationAdherenceBucket(BaseModel):
    label: str
    scheduled_count: int
    taken_count: int
    missed_count: int
    skipped_count: int
    adherence_rate: float


class MissedTimeSlotRead(BaseModel):
    time_of_day: str
    scheduled_count: int
    missed_count: int
    missed_rate: float


class MedicationAdherenceSummaryRead(BaseModel):
    user_id: int
    period: str
    start_date: date
    end_date: date
    scheduled_count: int
    taken_count: int
    missed_count: int
    skipped_count: int
    adherence_rate: float
    buckets: list[MedicationAdherenceBucket] = Field(default_factory=list)
    missed_time_slots: list[MissedTimeSlotRead] = Field(default_factory=list)
    coaching_messages: list[str] = Field(default_factory=list)
