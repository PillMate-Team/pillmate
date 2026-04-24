from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserMedicationCreate(BaseModel):
    medication_id: int
    dosage: str | None = Field(default=None, max_length=50)
    frequency: str | None = Field(default=None, max_length=50)


class UserMedicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    medication_id: int
    dosage: str | None
    frequency: str | None
    started_at: datetime
