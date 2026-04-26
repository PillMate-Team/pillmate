from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.medication import Medication
from app.schemas.medication import MedicationCreate, MedicationUpdate


def get_medication_or_404(db: Session, medication_id: int) -> Medication:
    medication = db.query(Medication).filter(Medication.id == medication_id).first()
    if not medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found.")
    return medication


def get_medication_by_item_seq_or_404(db: Session, item_seq: str) -> Medication:
    medication = db.query(Medication).filter(Medication.item_seq == item_seq).first()
    if not medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found.")
    return medication


def create_medication(db: Session, payload: MedicationCreate) -> Medication:
    existing_medication = db.query(Medication).filter(Medication.item_seq == payload.item_seq).first()
    if existing_medication:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Medication already exists.")

    medication = Medication(**payload.model_dump())
    db.add(medication)
    db.commit()
    db.refresh(medication)
    return medication


def update_medication(db: Session, medication_id: int, payload: MedicationUpdate) -> Medication:
    medication = get_medication_or_404(db, medication_id)
    updates = payload.model_dump(exclude_unset=True)

    if "item_seq" in updates:
        existing_medication = (
            db.query(Medication)
            .filter(Medication.item_seq == updates["item_seq"], Medication.id != medication_id)
            .first()
        )
        if existing_medication:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Medication already exists.")

    for key, value in updates.items():
        setattr(medication, key, value)

    db.commit()
    db.refresh(medication)
    return medication


def delete_medication(db: Session, medication_id: int) -> None:
    medication = get_medication_or_404(db, medication_id)
    db.delete(medication)
    db.commit()
