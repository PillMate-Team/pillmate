from typing import Any, Literal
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
    risk_level: Literal["safe", "caution", "risk"]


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
    # Deterministic match against the user's registered allergies/chronic diseases —
    # computed in code (like dur_warnings), never left to the LLM to notice on its own.
    allergy_warnings: list[str] = Field(default_factory=list)
    ai_report: str | None = None
    status: str
    error: str | None = None


class MedicationAdviceCoreFields(BaseModel):
    """The 5 free-text fields that make up the chatbot's advice.

    Shared base for MedicationAdviceLLMOutput (what we force the model to fill) and
    MedicationAdviceStructuredAnswer (what we return to the client), so the field
    definitions live in exactly one place instead of two copies drifting apart.
    """

    patient_status: str | None = Field(
        default=None,
        description="확인한 환자 상태(복용 중인 약, 알레르기, 기저질환, 현재 증상) 요약. 특이사항이 없으면 null.",
    )
    cautions: str | None = Field(default=None, description="이번 답변에서 사용자가 주의해야 할 점. 없으면 null.")
    possible_ingredients_or_medicines: str | None = Field(
        default=None, description="일반적으로 고려할 수 있는 성분 또는 약. 없으면 null."
    )
    harmful_combinations: str | None = Field(
        default=None, description="피해야 할 약 또는 조합. 없으면 null."
    )
    when_to_consult: str | None = Field(
        default=None, description="의사 또는 약사 상담이 필요한 경우. 없으면 null."
    )


class MedicationAdviceLLMOutput(MedicationAdviceCoreFields):
    """Schema the model is forced to fill via OpenAI structured outputs.

    Used instead of asking the model for free-form text with literal Korean section
    headers and then scanning its prose for those headers — that approach breaks the
    moment the model rewords a header, so the fields here are the only contract.

    Deliberately does NOT include danger_symptoms/detected_drug_names: those are
    produced by our own deterministic, rule-based code (keyword detection, a
    dedicated extraction step), not by this LLM call — see
    MedicationAdviceStructuredAnswer, which adds them back for the API response.
    """


class MedicationAdviceStructuredAnswer(MedicationAdviceCoreFields):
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
