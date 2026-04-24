from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.medication import Medication
from app.schemas.medication import MedicationCreate


def create_medication(db: Session, payload: MedicationCreate) -> Medication:
    existing_medication = db.query(Medication).filter(Medication.item_seq == payload.item_seq).first()
    if existing_medication:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="이미 등록된 약품입니다.",
        )

    medication = Medication(**payload.model_dump())
    db.add(medication)
    db.commit()
    db.refresh(medication)
    return medication
