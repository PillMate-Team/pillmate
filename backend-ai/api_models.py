from typing import Any

from pydantic import BaseModel, Field


class MedicationAnalysisItem(BaseModel):
    drug_name: str
    item_seq: str | None = None
    manufacturer: str | None = None
    efficacy: str | None = None
    warning: str | None = None
    summary: str
    saved_to_db: bool = False


class OCRAnalysisResponse(BaseModel):
    extracted_text: str
    drug_names: list[str]
    medications: list[MedicationAnalysisItem]


class DrugSearchResult(BaseModel):
    item_seq: str
    drug_name: str
    manufacturer: str | None = None
    efficacy: str | None = None
    warning: str | None = None


class TextAnalysisRequest(BaseModel):
    extracted_text: str = Field(..., min_length=1)
    user_id: str | None = None
    save_to_db: bool = False


class InteractionAnalysisRequest(BaseModel):
    user_id: str | None = None
    drug_names: list[str] = Field(default_factory=list)


class InteractionAnalysisResponse(BaseModel):
    drug_names: list[str]
    item_codes: dict[str, str]
    dur_warnings: list[str]
    ai_report: str


class MedicationAdviceChatRequest(BaseModel):
    user_id: int | str | None = None
    session_id: int | None = None
    message: str = Field(..., min_length=1)
    patient_context: dict[str, Any] = Field(default_factory=dict)
    conversation_history: list[dict[str, str]] = Field(default_factory=list)
    save_history: bool = True


class MedicationAdviceChatResponse(BaseModel):
    user_id: int | str | None = None
    session_id: int | None = None
    answer: str
    safety_notice: str
