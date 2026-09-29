from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
import requests

from app.database import get_db
from app.models.medication import Medication
from app.schemas.medication import MedicationCreate, MedicationRead, MedicationUpdate
from app.services.medication_service import (
    create_medication,
    delete_medication,
    get_medication_by_item_seq_or_404,
    get_medication_or_404,
    update_medication,
)

router = APIRouter(prefix="/medications", tags=["medications"])

SERVICE_KEY = "ff3f262b74c85dece13306034c188fc17fedd8a7c346a561d44443b17d1c79bd"


@router.post("", response_model=MedicationRead, status_code=201)
def create_medication_endpoint(payload: MedicationCreate, db: Session = Depends(get_db)):
    return create_medication(db, payload)


@router.get("", response_model=list[MedicationRead])
def list_medications(
    q: str | None = Query(default=None, description="Search by drug name or manufacturer."),
    db: Session = Depends(get_db),
):
    query = db.query(Medication)

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            (Medication.drug_name.ilike(pattern)) |
            (Medication.manufacturer.ilike(pattern))
        )

    return query.order_by(Medication.id.asc()).all()


@router.get("/search/drug")
def search_drug(item_name: str = Query(...)):
    url = "https://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"

    params = {
        "serviceKey": SERVICE_KEY,
        "pageNo": 1,
        "numOfRows": 10,
        "itemName": item_name,
        "type": "json",
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
    except (requests.RequestException, ValueError) as e:
        raise HTTPException(status_code=502, detail=f"의약품 공공 API 호출 실패: {e}")

    # 공공데이터 게이트웨이 에러는 body 없이 OpenAPI_ServiceResponse로 내려온다.
    gateway_error = data.get("OpenAPI_ServiceResponse")
    if gateway_error:
        header = gateway_error.get("cmmMsgHeader", {})
        raise HTTPException(
            status_code=502,
            detail=f"의약품 공공 API 오류: {header.get('errMsg')} ({header.get('returnReasonCode')})",
        )

    items = data.get("body", {}).get("items", [])

    if isinstance(items, dict):
        items = [items]

    return items


@router.get("/item-seq/{item_seq}", response_model=MedicationRead)
def get_medication_by_item_seq(item_seq: str, db: Session = Depends(get_db)):
    return get_medication_by_item_seq_or_404(db, item_seq)


@router.get("/{medication_id}", response_model=MedicationRead)
def get_medication(medication_id: int, db: Session = Depends(get_db)):
    return get_medication_or_404(db, medication_id)


@router.patch("/{medication_id}", response_model=MedicationRead)
def update_medication_endpoint(
    medication_id: int,
    payload: MedicationUpdate,
    db: Session = Depends(get_db),
):
    return update_medication(db, medication_id, payload)


@router.delete("/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medication_endpoint(medication_id: int, db: Session = Depends(get_db)):
    delete_medication(db, medication_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)