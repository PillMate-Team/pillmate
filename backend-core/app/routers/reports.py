from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.medication_alarm import MedicationAlarm
from app.models.medication_log import MedicationLog
from app.models.user import User
from app.models.user_medication import UserMedication
from app.utils.pdf_generator import generate_health_report_pdf

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _build_adherence_summary(db: Session, user_id: int) -> dict:
    now = datetime.utcnow()
    start_at = now - timedelta(days=30)
    logs = (
        db.query(MedicationLog)
        .filter(
            MedicationLog.user_id == user_id,
            MedicationLog.scheduled_at >= start_at,
            MedicationLog.scheduled_at <= now,
        )
        .all()
    )
    scheduled_count = len(logs)
    taken_count = sum(1 for log in logs if log.status == "taken")
    missed_count = sum(1 for log in logs if log.status == "missed")
    skipped_count = sum(1 for log in logs if log.status == "skipped")
    rate = round((taken_count / scheduled_count) * 100, 1) if scheduled_count else 0
    summary = (
        f"최근 30일 복약 기록 {scheduled_count}건 중 {taken_count}건을 복용 완료했습니다."
        if scheduled_count
        else "아직 복약 기록이 없습니다. 오늘 복약 체크부터 기록을 쌓을 수 있습니다."
    )
    return {
        "period": "최근 30일",
        "rate": rate,
        "scheduled_count": scheduled_count,
        "taken_on_time_count": taken_count,
        "missed_count": missed_count,
        "skipped_count": skipped_count,
        "summary": summary,
    }


def _build_report_data(db: Session, user_id: int) -> dict:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user_medications = (
        db.query(UserMedication)
        .options(joinedload(UserMedication.medication))
        .filter(UserMedication.user_id == user_id)
        .order_by(UserMedication.id.asc())
        .all()
    )
    medication_alarms = (
        db.query(MedicationAlarm)
        .filter(MedicationAlarm.user_id == user_id)
        .order_by(MedicationAlarm.intake_time.asc(), MedicationAlarm.id.asc())
        .all()
    )

    current_medications = []
    warnings = []

    for user_medication in user_medications:
        medication = user_medication.medication
        current_medications.append(
            {
                "name": medication.drug_name,
                "dosage": user_medication.dosage or "-",
                "frequency": user_medication.frequency or "-",
                "purpose": medication.efficacy or "-",
            }
        )
        if medication.warning:
            warnings.append(
                {
                    "level": "주의",
                    "description": medication.warning,
                    "source": f"{medication.drug_name} 주의사항",
                }
            )

    if not warnings:
        warnings.append(
            {
                "level": "확인 필요",
                "description": "현재 등록된 정보 기준으로 별도 주의사항이 없습니다. 실제 복용 전에는 의사 또는 약사 안내를 우선 확인하세요.",
                "source": "PillMate DB",
            }
        )

    alarm_items = [
        {
            "drug_name": alarm.drug_name,
            "dosage": f"{alarm.dosage}{alarm.unit}",
            "frequency": f"하루 {alarm.frequency}회",
            "intake_time": alarm.intake_time.strftime("%H:%M"),
        }
        for alarm in medication_alarms
    ]
    medication_names = [item["name"] for item in current_medications] or ["등록된 복용 약 없음"]
    warning_summaries = [f"{item['level']}: {item['description']}" for item in warnings]
    allergies = getattr(user, "allergies", None) or "미입력"
    chronic_diseases = getattr(user, "chronic_diseases", None) or "미입력"
    current_conditions = getattr(user, "current_conditions", None) or "미입력"

    ai_patient_summary = [
        f"사용자: {user.name} / 출생연도: {user.birth_year or '-'} / 성별: {user.gender or '-'}",
        f"알레르기: {allergies}",
        f"기저질환: {chronic_diseases}",
        f"현재 앓고 있는 질병/증상: {current_conditions}",
        f"현재 복용 중인 약: {', '.join(medication_names)}",
        f"복용 알림: {len(alarm_items)}건 등록",
        "주의사항: " + " | ".join(warning_summaries[:3]),
    ]
    ai_consultation_prompt = [
        "역할: PillMate 복약 상담 보조 AI. 진단이나 처방을 하지 말고, 등록된 환자 상태와 복용 약을 먼저 확인한 뒤 일반적인 의약품 정보를 안내한다.",
        "규칙: 현재 복용 약, 알레르기, 기저질환, 병용금기 가능성을 우선 확인한다. 전문의약품 임의 복용은 권하지 않는다.",
        "응답 형식: 확인한 환자 상태 / 주의해야 할 점 / 고려 가능한 일반의약품 또는 성분 / 피해야 할 약 또는 조합 / 병원·약사 상담이 필요한 경우.",
    ]

    return {
        "user_id": user.id,
        "user_name": user.name,
        "user_profile": {
            "name": user.name,
            "birth_year": user.birth_year or "-",
            "gender": user.gender or "-",
            "email": user.email,
            "allergies": allergies,
            "chronic_diseases": chronic_diseases,
            "current_conditions": current_conditions,
        },
        "current_medications": current_medications,
        "medication_alarms": alarm_items,
        "adherence": _build_adherence_summary(db, user.id),
        "warnings": warnings,
        "ai_patient_summary": ai_patient_summary,
        "ai_consultation_prompt": ai_consultation_prompt,
    }


@router.get("/pdf/{user_id}")
def download_health_report_pdf(user_id: int, db: Session = Depends(get_db)):
    report_data = _build_report_data(db, user_id)
    pdf_bytes = generate_health_report_pdf(report_data)
    filename = f"pillmate-health-report-user-{user_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/ai-context/{user_id}")
def get_health_report_ai_context(user_id: int, db: Session = Depends(get_db)):
    return _build_report_data(db, user_id)
