from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.medication_schedule import (
    MedicationAdherenceSummaryRead,
    MedicationLogRead,
    MedicationLogStatusUpdate,
    MedicationScheduleCreate,
    MedicationScheduleDetailRead,
    MedicationScheduleUpdate,
    TodayMedicationRead,
)
from app.services.medication_schedule_service import (
    create_schedule,
    delete_schedule,
    get_adherence_summary,
    get_schedule_or_404,
    list_schedules,
    list_today_medications,
    set_log_status,
    update_schedule,
)

router = APIRouter(prefix="/users/{user_id}", tags=["medication-schedules"])


@router.post("/medication-schedules", response_model=MedicationScheduleDetailRead, status_code=201)
def create_medication_schedule(user_id: int, payload: MedicationScheduleCreate, db: Session = Depends(get_db)):
    return create_schedule(db, user_id, payload)


@router.get("/medication-schedules", response_model=list[MedicationScheduleDetailRead])
def list_medication_schedules(
    user_id: int,
    enabled: bool | None = Query(default=None),
    alarm_enabled: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return list_schedules(db, user_id, enabled=enabled, alarm_enabled=alarm_enabled)


@router.get("/medication-schedules/{schedule_id}", response_model=MedicationScheduleDetailRead)
def get_medication_schedule(user_id: int, schedule_id: int, db: Session = Depends(get_db)):
    return get_schedule_or_404(db, user_id, schedule_id)


@router.patch("/medication-schedules/{schedule_id}", response_model=MedicationScheduleDetailRead)
def update_medication_schedule(
    user_id: int,
    schedule_id: int,
    payload: MedicationScheduleUpdate,
    db: Session = Depends(get_db),
):
    return update_schedule(db, user_id, schedule_id, payload)


@router.delete("/medication-schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medication_schedule(user_id: int, schedule_id: int, db: Session = Depends(get_db)):
    delete_schedule(db, user_id, schedule_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/today-medications", response_model=list[TodayMedicationRead])
def get_today_medications(
    user_id: int,
    target_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
):
    return list_today_medications(db, user_id, target_date)


@router.post("/today-medications/{schedule_id}/status", response_model=MedicationLogRead)
def update_today_medication_status(
    user_id: int,
    schedule_id: int,
    payload: MedicationLogStatusUpdate,
    target_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
):
    return set_log_status(db, user_id, schedule_id, target_date, payload)


@router.get("/medication-adherence", response_model=MedicationAdherenceSummaryRead)
def get_medication_adherence(
    user_id: int,
    period: str = Query(default="weekly", pattern="^(weekly|monthly)$"),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return get_adherence_summary(db, user_id, period=period, end_date=end_date)
