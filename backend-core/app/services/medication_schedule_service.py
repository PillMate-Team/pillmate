from datetime import date, datetime, time

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.medication_log import MedicationLog
from app.models.medication_schedule import MedicationSchedule
from app.models.user_medication import UserMedication
from app.schemas.medication_schedule import MedicationLogStatusUpdate, MedicationScheduleCreate, MedicationScheduleUpdate
from app.services.user_medication_service import ensure_user_exists

VALID_LOG_STATUSES = {"scheduled", "taken", "missed", "skipped"}


def _scheduled_at(target_date: date, scheduled_time: time) -> datetime:
    return datetime.combine(target_date, scheduled_time)


def get_schedule_or_404(db: Session, user_id: int, schedule_id: int) -> MedicationSchedule:
    schedule = (
        db.query(MedicationSchedule)
        .join(UserMedication, MedicationSchedule.user_medication_id == UserMedication.id)
        .options(
            joinedload(MedicationSchedule.user_medication).joinedload(UserMedication.medication),
        )
        .filter(MedicationSchedule.id == schedule_id, UserMedication.user_id == user_id)
        .first()
    )
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication schedule not found.")
    return schedule


def create_schedule(db: Session, user_id: int, payload: MedicationScheduleCreate) -> MedicationSchedule:
    ensure_user_exists(db, user_id)
    user_medication = (
        db.query(UserMedication)
        .filter(UserMedication.id == payload.user_medication_id, UserMedication.user_id == user_id)
        .first()
    )
    if not user_medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User medication not found.")

    schedule = MedicationSchedule(
        user_medication_id=payload.user_medication_id,
        time_of_day=payload.time_of_day,
        scheduled_time=payload.scheduled_time,
        meal_timing=payload.meal_timing,
        enabled=payload.enabled,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return get_schedule_or_404(db, user_id, schedule.id)


def list_schedules(db: Session, user_id: int, enabled: bool | None = None) -> list[MedicationSchedule]:
    ensure_user_exists(db, user_id)
    query = (
        db.query(MedicationSchedule)
        .join(UserMedication, MedicationSchedule.user_medication_id == UserMedication.id)
        .options(
            joinedload(MedicationSchedule.user_medication).joinedload(UserMedication.medication),
        )
        .filter(UserMedication.user_id == user_id)
    )
    if enabled is not None:
        query = query.filter(MedicationSchedule.enabled == enabled)
    return query.order_by(MedicationSchedule.scheduled_time.asc(), MedicationSchedule.id.asc()).all()


def update_schedule(
    db: Session,
    user_id: int,
    schedule_id: int,
    payload: MedicationScheduleUpdate,
) -> MedicationSchedule:
    schedule = get_schedule_or_404(db, user_id, schedule_id)
    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(schedule, key, value)
    db.commit()
    db.refresh(schedule)
    return get_schedule_or_404(db, user_id, schedule.id)


def delete_schedule(db: Session, user_id: int, schedule_id: int) -> None:
    schedule = get_schedule_or_404(db, user_id, schedule_id)
    db.delete(schedule)
    db.commit()


def list_today_medications(db: Session, user_id: int, target_date: date) -> list[dict]:
    schedules = list_schedules(db, user_id, enabled=True)
    if not schedules:
        return []

    start_at = datetime.combine(target_date, time.min)
    end_at = datetime.combine(target_date, time.max)
    logs = (
        db.query(MedicationLog)
        .filter(
            MedicationLog.user_id == user_id,
            MedicationLog.scheduled_at >= start_at,
            MedicationLog.scheduled_at <= end_at,
        )
        .all()
    )
    logs_by_schedule_id = {log.schedule_id: log for log in logs}

    items = []
    now = datetime.utcnow()
    for schedule in schedules:
        scheduled_at = _scheduled_at(target_date, schedule.scheduled_time)
        log = logs_by_schedule_id.get(schedule.id)
        computed_status = log.status if log else ("missed" if scheduled_at < now and target_date <= now.date() else "scheduled")
        items.append(
            {
                "schedule": schedule,
                "log": log,
                "target_date": target_date,
                "scheduled_at": scheduled_at,
                "status": computed_status,
            }
        )
    return items


def set_log_status(
    db: Session,
    user_id: int,
    schedule_id: int,
    target_date: date,
    payload: MedicationLogStatusUpdate,
) -> MedicationLog:
    if payload.status not in VALID_LOG_STATUSES:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid medication log status.")

    schedule = get_schedule_or_404(db, user_id, schedule_id)
    scheduled_at = _scheduled_at(target_date, schedule.scheduled_time)
    log = (
        db.query(MedicationLog)
        .filter(MedicationLog.schedule_id == schedule_id, MedicationLog.scheduled_at == scheduled_at)
        .first()
    )

    taken_at = payload.taken_at
    if payload.status == "taken" and taken_at is None:
        taken_at = datetime.utcnow()
    if payload.status != "taken":
        taken_at = None

    if not log:
        log = MedicationLog(
            user_id=user_id,
            user_medication_id=schedule.user_medication_id,
            schedule_id=schedule_id,
            scheduled_at=scheduled_at,
            status=payload.status,
            taken_at=taken_at,
        )
        db.add(log)
    else:
        log.status = payload.status
        log.taken_at = taken_at

    db.commit()
    db.refresh(log)
    return log
