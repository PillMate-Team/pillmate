from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.medication import MedicationRead


class UserMedicationCreate(BaseModel):
    medication_id: int
    dosage: str | None = Field(default=None, max_length=50)
    frequency: str | None = Field(default=None, max_length=50)


class UserMedicationCreateByItemSeq(BaseModel):
    item_seq: str = Field(..., max_length=50)
    dosage: str | None = Field(default=None, max_length=50)
    frequency: str | None = Field(default=None, max_length=50)


class UserMedicationCreateFromExternal(UserMedicationCreateByItemSeq):
    drug_name: str = Field(..., max_length=100)
    manufacturer: str | None = Field(default=None, max_length=100)
    efficacy: str | None = None
    warning: str | None = None


class UserMedicationUpdate(BaseModel):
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


class UserMedicationDetailRead(UserMedicationRead):
    medication: MedicationRead
