from datetime import time
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medication_alarm import MedicationAlarm as Alarm

router = APIRouter(prefix="/alarm", tags=["alarm"])


class AlarmRegisterRequest(BaseModel):
    user_id: int
    drug_name: str
    dosage: int
    unit: str
    frequency: int
    intake_time: time


class AlarmRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    drug_name: str
    dosage: int
    unit: str
    frequency: int
    intake_time: time


class AlarmResponse(BaseModel):
    message: str
    data: AlarmRead


class AlarmListResponse(BaseModel):
    message: str
    data: list[AlarmRead]


@router.post("/register", response_model=AlarmResponse, status_code=status.HTTP_201_CREATED)
def alarm_register(data: AlarmRegisterRequest, db: Session = Depends(get_db)):
    new_alarm = Alarm(
        user_id=data.user_id,
        drug_name=data.drug_name,
        dosage=data.dosage,
        unit=data.unit,
        frequency=data.frequency,
        intake_time=data.intake_time
    )

    db.add(new_alarm)
    db.commit()
    db.refresh(new_alarm)


    return {
        "message": "알람 등록 완료",
        "data": new_alarm,
    }
    
@router.get("/list", response_model=AlarmListResponse)
def alarm_list(user_id: int, db: Session = Depends(get_db)):
    alarms = db.query(Alarm).filter(Alarm.user_id == user_id).order_by(Alarm.intake_time.asc(), Alarm.id.asc()).all()

    return {
        "message": f"{user_id}의 알람 목록",
        "data": alarms
    }

@router.delete("/delete")
def alarm_delete(user_id: int, drug_name: str, db: Session = Depends(get_db)):
    alarm_to_delete = db.query(Alarm).filter(Alarm.user_id == user_id, Alarm.drug_name == drug_name).first()
    if not alarm_to_delete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alarm not found.")
    db.delete(alarm_to_delete)
    db.commit()
    return {
        "message": f"{user_id}의 {drug_name} 알람 삭제 완료"
    }
