from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medication import Medication
from app.schemas.medication import MedicationCreate, MedicationRead
from app.services.medication_service import create_medication

router = APIRouter(prefix="/medications", tags=["medications"])


@router.post("", response_model=MedicationRead, status_code=201)
def create_medication_endpoint(payload: MedicationCreate, db: Session = Depends(get_db)):
    return create_medication(db, payload)


@router.get("", response_model=list[MedicationRead])
def list_medications(db: Session = Depends(get_db)):
    return db.query(Medication).order_by(Medication.id.asc()).all()
