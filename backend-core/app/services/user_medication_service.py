from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.medication import Medication
from app.models.user import User
from app.models.user_medication import UserMedication
from app.schemas.user_medication import UserMedicationCreate


def assign_medication_to_user(db: Session, user_id: int, payload: UserMedicationCreate) -> UserMedication:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="사용자를 찾을 수 없습니다.")

    medication = db.query(Medication).filter(Medication.id == payload.medication_id).first()
    if not medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="약품을 찾을 수 없습니다.")

    existing_mapping = (
        db.query(UserMedication)
        .filter(
            UserMedication.user_id == user_id,
            UserMedication.medication_id == payload.medication_id,
        )
        .first()
    )
    if existing_mapping:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="이미 약통에 등록된 약품입니다.",
        )

    user_medication = UserMedication(user_id=user_id, **payload.model_dump())
    db.add(user_medication)
    db.commit()
    db.refresh(user_medication)
    return user_medication
