from datetime import time
from fastapi import APIRouter,Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medication_alarm import MedicationAlarm as Alarm

router = APIRouter(prefix="/alarm",tags=["alarm"])


class AlarmRegisterRequest(BaseModel):
    user_id: str
    drug_name: str
    dosage: int
    unit: str
    frequency: int
    intake_time: time



@router.post("/register")
def alarm_register(data: AlarmRegisterRequest,
                   db: Session = Depends(get_db)):
    # TODO: 알람 등록 로직 구현 (DB 저장 등)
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
        "data": {
            "user_id": data.user_id,
            "drug_name": data.drug_name,
            "dosage": data.dosage,
            "unit": data.unit,
            "frequency": data.frequency,
            "intake_time": data.intake_time
        }
    }
    
@router.get("/list")
def alarm_list(user_id: str, db: Session = Depends(get_db)):
    # TODO: 알람 목록 조회 로직 구현 (DB에서 user_id에 해당하는 알람 조회 등)
    alarms = (db.query(Alarm).filter(Alarm.user_id == user_id).all())

    return {
        "message": f"{user_id}의 알람 목록",
        "data": alarms
    }

@router.delete("/delete")
def alarm_delete(user_id: str, drug_name: str, db: Session = Depends(get_db)):
    # TODO: 알람 삭제 로직 구현 (DB에서 해당 알람 삭제 등)
    alarm_to_delete = db.query(Alarm).filter(Alarm.user_id == user_id, Alarm.drug_name == drug_name).first()
    if not alarm_to_delete:
        return {
            "message": "알람이 존재하지 않습니다."
        }
    db.delete(alarm_to_delete)
    db.commit()
    return {
        "message": f"{user_id}의 {drug_name} 알람 삭제 완료"
    }