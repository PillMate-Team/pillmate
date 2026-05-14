from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(..., max_length=50)
    birth_year: int | None = Field(default=None, ge=1900, le=2100)
    gender: str | None = Field(default=None, max_length=10)
    allergies: str | None = Field(default=None, max_length=255)
    chronic_diseases: str | None = Field(default=None, max_length=255)
    current_conditions: str | None = Field(default=None, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=4, max_length=100)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=50)
    birth_year: int | None = Field(default=None, ge=1900, le=2100)
    gender: str | None = Field(default=None, max_length=10)
    allergies: str | None = Field(default=None, max_length=255)
    chronic_diseases: str | None = Field(default=None, max_length=255)
    current_conditions: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=4, max_length=100)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    birth_year: int | None
    gender: str | None
    allergies: str | None
    chronic_diseases: str | None
    current_conditions: str | None
    email: EmailStr
    created_at: datetime
