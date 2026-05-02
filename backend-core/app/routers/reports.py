from fastapi import APIRouter, Response

from app.utils.pdf_generator import generate_health_report_pdf

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _get_dummy_report_data(user_id: int) -> dict:
    return {
        "user_id": user_id,
        "current_medications": [
            {"name": "아모잘탄정", "dosage": "1정", "frequency": "하루 1회 아침", "purpose": "혈압 관리"},
            {"name": "타이레놀정 500mg", "dosage": "1정", "frequency": "필요 시", "purpose": "해열 및 진통"},
        ],
        "supplements": [
            {"name": "비타민 D", "dosage": "1000 IU", "frequency": "하루 1회"},
            {"name": "오메가3", "dosage": "1캡슐", "frequency": "저녁 식후"},
        ],
        "adherence": {
            "period": "최근 30일",
            "rate": 92,
            "scheduled_count": 60,
            "taken_on_time_count": 55,
            "missed_count": 5,
            "summary": "최근 30일 기준 복약 순응도는 양호합니다. 저녁 복약 시간대의 누락이 일부 있어 알림 설정을 권장합니다.",
        },
        "warnings": [
            {
                "level": "주의",
                "description": "진통제를 장기간 복용할 경우 간 기능 부담이 커질 수 있습니다.",
                "source": "복약 이력 및 일반 의약품 주의사항 기반",
            },
            {
                "level": "안전",
                "description": "현재 더미 데이터 기준으로 치명적인 병용금기 조합은 확인되지 않았습니다.",
                "source": "상호작용 분석 더미 결과",
            },
        ],
    }


@router.get("/pdf/{user_id}")
def download_health_report_pdf(user_id: int):
    pdf_bytes = generate_health_report_pdf(_get_dummy_report_data(user_id))
    filename = f"pillmate-health-report-user-{user_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
