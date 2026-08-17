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


class OCRMedicationCandidate(BaseModel):
    source_drug_name: str
    item_seq: str
    drug_name: str
    manufacturer: str | None = None
    efficacy: str | None = None
    warning: str | None = None
    frequency_per_day: int = 1
    end_date: str | None = None


class OCRCandidateResponse(BaseModel):
    extracted_text: str
    detected_drug_names: list[str]
    candidates: list[OCRMedicationCandidate]


class OCRTextCandidateRequest(BaseModel):
    extracted_text: str = Field(..., min_length=1)
    limit_per_drug: int = Field(default=5, ge=1, le=10)


class OCRSelectedMedication(BaseModel):
    item_seq: str = Field(..., max_length=50)
    drug_name: str = Field(..., max_length=100)
    manufacturer: str | None = Field(default=None, max_length=100)
    efficacy: str | None = None
    warning: str | None = None
    dosage: str | None = Field(default=None, max_length=50)
    frequency: str | None = Field(default=None, max_length=50)
    frequency_per_day: int = Field(default=1, ge=1, le=4)
    end_date: str | None = None


class OCRRegisterSelectionRequest(BaseModel):
    user_id: int
    medications: list[OCRSelectedMedication] = Field(..., min_length=1)
    interaction_confirmed: bool = False


class OCRRegisterSelectionResponse(BaseModel):
    user_id: int
    saved_count: int
    saved_medications: list[dict[str, Any]]


class OCRInteractionCheckRequest(BaseModel):
    user_id: int
    medications: list[OCRSelectedMedication] = Field(..., min_length=1)


class OCRInteractionCheckResponse(BaseModel):
    user_id: int
    existing_drug_names: list[str] = Field(default_factory=list)
    new_drug_names: list[str] = Field(default_factory=list)
    checked_drug_names: list[str] = Field(default_factory=list)
    item_codes: dict[str, str] = Field(default_factory=dict)
    dur_warnings: list[str] = Field(default_factory=list)
    ai_report: str | None = None
    risk_level: str
    status: str
    can_register: bool
    message: str
    error: str | None = None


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
    include_structured_response: bool = False


class MedicationAdviceSafetySignal(BaseModel):
    keyword: str
    guidance: str


class MedicationAdviceDrugCheck(BaseModel):
    detected_drug_names: list[str] = Field(default_factory=list)
    existing_drug_names: list[str] = Field(default_factory=list)
    checked_drug_names: list[str] = Field(default_factory=list)
    item_codes: dict[str, str] = Field(default_factory=dict)
    dur_warnings: list[str] = Field(default_factory=list)
    ai_report: str | None = None
    status: str
    error: str | None = None


class MedicationAdviceStructuredAnswer(BaseModel):
    patient_status: str | None = None
    cautions: str | None = None
    possible_ingredients_or_medicines: str | None = None
    harmful_combinations: str | None = None
    when_to_consult: str | None = None
    danger_symptoms: list[MedicationAdviceSafetySignal] = Field(default_factory=list)
    detected_drug_names: list[str] = Field(default_factory=list)


class MedicationAdviceChatResponse(BaseModel):
    user_id: int | str | None = None
    session_id: int | None = None
    answer: str
    safety_notice: str
    danger_symptoms: list[MedicationAdviceSafetySignal] = Field(default_factory=list)
    drug_check: MedicationAdviceDrugCheck | None = None
    structured_answer: MedicationAdviceStructuredAnswer | None = None
