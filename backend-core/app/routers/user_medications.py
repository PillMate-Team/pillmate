from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.user_medication import UserMedication
from app.schemas.user_medication import (
    UserMedicationCreate,
    UserMedicationCreateByItemSeq,
    UserMedicationCreateFromExternal,
    UserMedicationDetailRead,
    UserMedicationUpdate,
)
from app.services.user_medication_service import (
    assign_external_medication_to_user,
    assign_medication_to_user,
    assign_medication_to_user_by_item_seq,
    delete_user_medication,
    ensure_user_exists,
    get_user_medication_or_404,
    update_user_medication,
)

router = APIRouter(prefix="/users/{user_id}/medications", tags=["user-medications"])


@router.post("", response_model=UserMedicationDetailRead, status_code=201)
def add_user_medication(user_id: int, payload: UserMedicationCreate, db: Session = Depends(get_db)):
    return assign_medication_to_user(db, user_id, payload)


@router.post("/by-item-seq", response_model=UserMedicationDetailRead, status_code=201)
def add_user_medication_by_item_seq(
    user_id: int,
    payload: UserMedicationCreateByItemSeq,
    db: Session = Depends(get_db),
):
    return assign_medication_to_user_by_item_seq(db, user_id, payload)


@router.post("/from-external", response_model=UserMedicationDetailRead, status_code=201)
def add_user_medication_from_external(
    user_id: int,
    payload: UserMedicationCreateFromExternal,
    db: Session = Depends(get_db),
):
    return assign_external_medication_to_user(db, user_id, payload)


@router.get("", response_model=list[UserMedicationDetailRead])
def list_user_medications(user_id: int, db: Session = Depends(get_db)):
    ensure_user_exists(db, user_id)
    return (
        db.query(UserMedication)
        .options(joinedload(UserMedication.medication))
        .filter(UserMedication.user_id == user_id)
        .order_by(UserMedication.id.asc())
        .all()
    )


@router.get("/{user_medication_id}", response_model=UserMedicationDetailRead)
def get_user_medication(user_id: int, user_medication_id: int, db: Session = Depends(get_db)):
    return get_user_medication_or_404(db, user_id, user_medication_id)


@router.patch("/{user_medication_id}", response_model=UserMedicationDetailRead)
def update_user_medication_endpoint(
    user_id: int,
    user_medication_id: int,
    payload: UserMedicationUpdate,
    db: Session = Depends(get_db),
):
    return update_user_medication(db, user_id, user_medication_id, payload)


@router.delete("/{user_medication_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_medication_endpoint(user_id: int, user_medication_id: int, db: Session = Depends(get_db)):
    delete_user_medication(db, user_id, user_medication_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
