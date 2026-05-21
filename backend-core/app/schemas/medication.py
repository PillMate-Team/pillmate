from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MedicationCreate(BaseModel):
    item_seq: str = Field(..., max_length=50)
    drug_name: str = Field(..., max_length=100)
    manufacturer: str | None = Field(default=None, max_length=100)
    efficacy: str | None = None
    warning: str | None = None


class MedicationUpdate(BaseModel):
    item_seq: str | None = Field(default=None, max_length=50)
    drug_name: str | None = Field(default=None, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=100)
    efficacy: str | None = None
    warning: str | None = None


class MedicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_seq: str
    drug_name: str
    manufacturer: str | None
    efficacy: str | None
    warning: str | None
    created_at: datetime | None

    @field_validator("created_at", mode="before")
    @classmethod
    def normalize_mysql_zero_date(cls, value):
        if value in {"0000-00-00 00:00:00", "0000-00-00"}:
            return None
        return value
