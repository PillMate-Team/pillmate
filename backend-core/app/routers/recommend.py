
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.reports import _build_report_data
from app.utils.recommend_ai import recommend_drug
import os

router = APIRouter(prefix="/api/recommend", tags=["recommend"])

@router.get("/recommend/{user_id}")
def get_drug_recommendation(user_id: int, db: Session = Depends(get_db)):
    report_data = _build_report_data(db, user_id)
    recommendation = recommend_drug(
        report_data=report_data,
        api_key=os.getenv("OPENAI_API_KEY"),
        model="gpt-4o"
    )
    return {"recommendation": recommendation}
