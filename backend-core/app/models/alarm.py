from datetime import datetime

from sqlalchemy import Column, Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Alarm(Base):
    __tablename__ = "alarms"
    id = Column(Integer, primary_key=True, index=True) #id 형식 미정
    user_id = Column(String(50), nullable=False)       #id 형식 미정
    drug_name = Column(String(100), nullable=False)
    dosage = Column(Integer, nullable=False)
    unit = Column(String(20), nullable=False)       #Enum 방식 고려(미구현)
    frequency = Column(Integer, nullable=False)
    intake_time = Column(Time, nullable=False)
