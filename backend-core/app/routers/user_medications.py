from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user_medication import UserMedication
from app.schemas.user_medication import UserMedicationCreate, UserMedicationRead
from app.services.user_medication_service import assign_medication_to_user

router = APIRouter(prefix="/users/{user_id}/medications", tags=["user-medications"])


@router.post("", response_model=UserMedicationRead, status_code=201)
def add_user_medication(user_id: int, payload: UserMedicationCreate, db: Session = Depends(get_db)):
    return assign_medication_to_user(db, user_id, payload)


@router.get("", response_model=list[UserMedicationRead])
def list_user_medications(user_id: int, db: Session = Depends(get_db)):
    return (
        db.query(UserMedication)
        .filter(UserMedication.user_id == user_id)
        .order_by(UserMedication.id.asc())
        .all()
    )
