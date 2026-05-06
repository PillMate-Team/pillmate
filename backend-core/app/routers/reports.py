from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.user import User
from app.models.user_medication import UserMedication
from app.utils.pdf_generator import generate_health_report_pdf

router = APIRouter(prefix="/api/reports", tags=["reports"])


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
                "description": "현재 등록된 약 정보 기준으로 별도 주의사항이 없습니다. 실제 복약 전에는 의료진 안내를 우선 확인하세요.",
                "source": "PillMate DB",
            }
        )

    return {
        "user_id": user.id,
        "user_name": user.name,
        "current_medications": current_medications,
        "supplements": [],
        "adherence": {
            "period": "최근 30일",
            "rate": 0,
            "scheduled_count": 0,
            "taken_on_time_count": 0,
            "missed_count": 0,
            "summary": "아직 복약 기록 테이블이 연결되지 않아 순응도 통계는 준비 중입니다.",
        },
        "warnings": warnings,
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
