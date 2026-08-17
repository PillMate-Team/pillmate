from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.medication import Medication
from app.models.user import User
from app.models.user_medication import UserMedication
from app.schemas.user_medication import (
    UserMedicationCreate,
    UserMedicationCreateByItemSeq,
    UserMedicationCreateFromExternal,
    UserMedicationUpdate,
)


def ensure_user_exists(db: Session, user_id: int) -> None:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")


def get_user_medication_or_404(db: Session, user_id: int, user_medication_id: int) -> UserMedication:
    user_medication = (
        db.query(UserMedication)
        .options(joinedload(UserMedication.medication))
        .filter(UserMedication.id == user_medication_id, UserMedication.user_id == user_id)
        .first()
    )
    if not user_medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User medication not found.")
    return user_medication


def _create_user_medication(
    db: Session,
    user_id: int,
    medication_id: int,
    dosage: str | None,
    frequency: str | None,
    end_date: date | None = None,
) -> UserMedication:
    existing_mapping = (
        db.query(UserMedication)
        .options(joinedload(UserMedication.medication))
        .filter(
            UserMedication.user_id == user_id,
            UserMedication.medication_id == medication_id,
        )
        .first()
    )
    if existing_mapping:
        return existing_mapping

    user_medication = UserMedication(
        user_id=user_id,
        medication_id=medication_id,
        dosage=dosage,
        frequency=frequency,
        end_date=end_date,
    )
    db.add(user_medication)
    db.commit()
    db.refresh(user_medication)
    user_medication.medication
    return user_medication


def assign_medication_to_user(db: Session, user_id: int, payload: UserMedicationCreate) -> UserMedication:
    ensure_user_exists(db, user_id)

    medication = db.query(Medication).filter(Medication.id == payload.medication_id).first()
    if not medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found.")

    return _create_user_medication(db, user_id, payload.medication_id, payload.dosage, payload.frequency, payload.end_date)


def assign_medication_to_user_by_item_seq(
    db: Session,
    user_id: int,
    payload: UserMedicationCreateByItemSeq,
) -> UserMedication:
    ensure_user_exists(db, user_id)

    medication = db.query(Medication).filter(Medication.item_seq == payload.item_seq).first()
    if not medication:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found.")

    return _create_user_medication(db, user_id, medication.id, payload.dosage, payload.frequency, payload.end_date)


def assign_external_medication_to_user(
    db: Session,
    user_id: int,
    payload: UserMedicationCreateFromExternal,
) -> UserMedication:
    ensure_user_exists(db, user_id)

    medication = db.query(Medication).filter(Medication.item_seq == payload.item_seq).first()
    if not medication:
        medication = Medication(
            item_seq=payload.item_seq,
            drug_name=payload.drug_name,
            manufacturer=payload.manufacturer,
            efficacy=payload.efficacy,
            warning=payload.warning,
        )
        db.add(medication)
        db.commit()
        db.refresh(medication)

    return _create_user_medication(db, user_id, medication.id, payload.dosage, payload.frequency, payload.end_date)


def update_user_medication(
    db: Session,
    user_id: int,
    user_medication_id: int,
    payload: UserMedicationUpdate,
) -> UserMedication:
    user_medication = get_user_medication_or_404(db, user_id, user_medication_id)
    updates = payload.model_dump(exclude_unset=True)

    for key, value in updates.items():
        setattr(user_medication, key, value)

    db.commit()
    db.refresh(user_medication)
    return user_medication


def delete_user_medication(db: Session, user_id: int, user_medication_id: int) -> None:
    user_medication = get_user_medication_or_404(db, user_id, user_medication_id)
    db.delete(user_medication)
    db.commit()
