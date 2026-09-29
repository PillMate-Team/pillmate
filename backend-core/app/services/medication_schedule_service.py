from collections import defaultdict
from datetime import date, datetime, time, timedelta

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


def _date_range(start_date: date, end_date: date) -> list[date]:
    day_count = (end_date - start_date).days
    return [start_date + timedelta(days=offset) for offset in range(day_count + 1)]


def _calculate_rate(taken_count: int, scheduled_count: int) -> float:
    return round((taken_count / scheduled_count) * 100, 1) if scheduled_count else 0.0


def _default_time_of_day(schedule: MedicationSchedule) -> str:
    if schedule.time_of_day:
        return schedule.time_of_day
    hour = schedule.scheduled_time.hour
    if 5 <= hour < 11:
        return "아침"
    if 11 <= hour < 16:
        return "점심"
    if 16 <= hour < 21:
        return "저녁"
    return "밤"


def _display_time_slot(value: str) -> str:
    return {
        "morning": "아침",
        "afternoon": "점심",
        "evening": "저녁",
        "night": "밤",
    }.get(value, value)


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
        alarm_enabled=payload.alarm_enabled,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return get_schedule_or_404(db, user_id, schedule.id)


def list_schedules(
    db: Session, user_id: int, enabled: bool | None = None, alarm_enabled: bool | None = None
) -> list[MedicationSchedule]:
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
    if alarm_enabled is not None:
        query = query.filter(MedicationSchedule.alarm_enabled == alarm_enabled)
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


def get_adherence_summary(
    db: Session,
    user_id: int,
    period: str = "weekly",
    end_date: date | None = None,
) -> dict:
    ensure_user_exists(db, user_id)
    normalized_period = period.lower()
    if normalized_period not in {"weekly", "monthly"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="period must be weekly or monthly.")

    resolved_end_date = end_date or date.today()
    days = 7 if normalized_period == "weekly" else 30
    start_date = resolved_end_date - timedelta(days=days - 1)
    start_at = datetime.combine(start_date, time.min)
    end_at = datetime.combine(resolved_end_date, time.max)

    # NOTE: include disabled schedules too. Filtering to enabled=True here would wipe
    # already-recorded history for a medication the moment it's turned off.
    schedules = list_schedules(db, user_id)
    logs = (
        db.query(MedicationLog)
        .filter(
            MedicationLog.user_id == user_id,
            MedicationLog.scheduled_at >= start_at,
            MedicationLog.scheduled_at <= end_at,
        )
        .all()
    )
    # Keyed by day (not exact datetime): a schedule's time can be edited later, and an
    # existing log's recorded scheduled_at must still match so past days don't get
    # silently reinterpreted using the schedule's *current* time.
    logs_by_schedule_date = {(log.schedule_id, log.scheduled_at.date()): log for log in logs}

    bucket_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"scheduled": 0, "taken": 0, "missed": 0, "skipped": 0})
    time_slot_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"scheduled": 0, "missed": 0})
    total_scheduled = 0
    total_taken = 0
    total_missed = 0
    total_skipped = 0

    now = datetime.utcnow()
    for target_date in _date_range(start_date, resolved_end_date):
        bucket_label = target_date.isoformat() if normalized_period == "weekly" else target_date.strftime("%Y-%m")
        for schedule in schedules:
            if target_date < schedule.created_at.date():
                continue

            log = logs_by_schedule_date.get((schedule.id, target_date))

            if log is not None:
                # A record already exists for this day: trust it as-is, independent of
                # whatever the schedule's time/enabled state has since changed to.
                scheduled_at = log.scheduled_at
            elif not schedule.enabled:
                # No record, and the schedule is currently off — don't invent a
                # retroactive "missed" entry just because it got disabled later.
                continue
            else:
                scheduled_at = _scheduled_at(target_date, schedule.scheduled_time)

            if scheduled_at > now:
                continue

            status_value = log.status if log else "missed"
            if status_value == "scheduled" and scheduled_at < now:
                status_value = "missed"

            total_scheduled += 1
            bucket_stats[bucket_label]["scheduled"] += 1

            time_slot = _default_time_of_day(schedule)
            time_slot_stats[time_slot]["scheduled"] += 1

            if status_value == "taken":
                total_taken += 1
                bucket_stats[bucket_label]["taken"] += 1
            elif status_value == "skipped":
                total_skipped += 1
                bucket_stats[bucket_label]["skipped"] += 1
            else:
                total_missed += 1
                bucket_stats[bucket_label]["missed"] += 1
                time_slot_stats[time_slot]["missed"] += 1

    buckets = [
        {
            "label": label,
            "scheduled_count": values["scheduled"],
            "taken_count": values["taken"],
            "missed_count": values["missed"],
            "skipped_count": values["skipped"],
            "adherence_rate": _calculate_rate(values["taken"], values["scheduled"]),
        }
        for label, values in sorted(bucket_stats.items())
    ]
    missed_time_slots = [
        {
            "time_of_day": label,
            "scheduled_count": values["scheduled"],
            "missed_count": values["missed"],
            "missed_rate": round((values["missed"] / values["scheduled"]) * 100, 1) if values["scheduled"] else 0.0,
        }
        for label, values in sorted(
            time_slot_stats.items(),
            key=lambda item: (-item[1]["missed"], -item[1]["scheduled"], item[0]),
        )
        if values["missed"] > 0
    ]

    coaching_messages = _build_adherence_coaching_messages(
        adherence_rate=_calculate_rate(total_taken, total_scheduled),
        missed_time_slots=missed_time_slots,
        scheduled_count=total_scheduled,
    )

    return {
        "user_id": user_id,
        "period": normalized_period,
        "start_date": start_date,
        "end_date": resolved_end_date,
        "scheduled_count": total_scheduled,
        "taken_count": total_taken,
        "missed_count": total_missed,
        "skipped_count": total_skipped,
        "adherence_rate": _calculate_rate(total_taken, total_scheduled),
        "buckets": buckets,
        "missed_time_slots": missed_time_slots,
        "coaching_messages": coaching_messages,
    }


def _build_adherence_coaching_messages(
    *,
    adherence_rate: float,
    missed_time_slots: list[dict],
    scheduled_count: int,
) -> list[str]:
    if scheduled_count == 0:
        return ["아직 복용 일정 기록이 없어요. 먼저 복용 시간을 등록해 주세요."]

    messages: list[str] = []
    if adherence_rate >= 90:
        messages.append("복용 기록을 잘 지키고 있어요. 지금 패턴을 유지해 보세요.")
    elif adherence_rate >= 70:
        messages.append("복용률이 조금 아쉬워요. 알림 시간과 실제 복용 시간을 다시 맞춰보면 좋아요.")
    else:
        messages.append("복용을 놓친 기록이 많아요. 자주 놓치는 시간대부터 알림을 조정해 보세요.")

    if missed_time_slots:
        worst_slot = missed_time_slots[0]
        label = _display_time_slot(worst_slot["time_of_day"])
        messages.append(f"{label} 약을 자주 놓치고 있어요. 이 시간대 알림을 더 눈에 띄게 설정해 보세요.")

    return messages
