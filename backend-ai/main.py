from fastapi import FastAPI, File, Form, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from api_models import (
    DrugSearchResult,
    InteractionAnalysisRequest,
    InteractionAnalysisResponse,
    MedicationAdviceChatRequest,
    MedicationAdviceChatResponse,
    OCRCandidateResponse,
    OCRAnalysisResponse,
    OCRInteractionCheckRequest,
    OCRInteractionCheckResponse,
    OCRRegisterSelectionRequest,
    OCRRegisterSelectionResponse,
    OCRTextCandidateRequest,
    TextAnalysisRequest,
)

from services.chat_service import generate_medication_advice
from services.interaction_service import analyze_interactions
from services.ocr_service import analyze_extracted_text, analyze_uploaded_image
from services.ocr_registration_service import (
    build_ocr_candidates_from_image,
    build_ocr_candidates_from_text,
    check_selected_medication_interactions,
    register_selected_medications,
)

from services.drug_info_service import search_medications_from_api
from config import DRUG_API_KEY


app = FastAPI(
    title="PillMate Backend AI",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


# =========================
# Drug Search API
# =========================
@app.get("/search/drug")
def search_drug(
    query: str = Query(
        ...,
        min_length=1,
        description="Drug name search keyword",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=30,
    ),
):
    return search_medications_from_api(
        query=query,
        api_key=DRUG_API_KEY,
        limit=limit,
    )


# =========================
# OCR Image Analysis
# =========================
@app.post("/analyze/image", response_model=OCRAnalysisResponse)
async def analyze_image_endpoint(
    file: UploadFile = File(...),
    user_id: str | None = Form(default=None),
    save_to_db: bool = Form(default=False),
):
    return await analyze_uploaded_image(
        file,
        user_id=user_id,
        save_to_db=save_to_db,
    )


# =========================
# OCR Text Analysis
# =========================
@app.post("/analyze/text", response_model=OCRAnalysisResponse)
def analyze_text_endpoint(payload: TextAnalysisRequest):
    return analyze_extracted_text(
        payload.extracted_text,
        user_id=payload.user_id,
        save_to_db=payload.save_to_db,
    )



# =========================
# Drug Interaction Analysis
# =========================
@app.post(
    "/interactions",
    response_model=InteractionAnalysisResponse,
)
def analyze_interactions_endpoint(
    payload: InteractionAnalysisRequest,
):
    return analyze_interactions(
        user_id=payload.user_id,
        drug_names=payload.drug_names,
    )

@app.post("/ocr/candidates/image", response_model=OCRCandidateResponse)
async def ocr_image_candidates_endpoint(
    file: UploadFile = File(...),
    limit_per_drug: int = Form(default=5),
):
    return await build_ocr_candidates_from_image(file, limit_per_drug=limit_per_drug)


@app.post("/ocr/candidates/text", response_model=OCRCandidateResponse)
def ocr_text_candidates_endpoint(payload: OCRTextCandidateRequest):
    return build_ocr_candidates_from_text(
        payload.extracted_text,
        limit_per_drug=payload.limit_per_drug,
    )


@app.post("/ocr/register-selection", response_model=OCRRegisterSelectionResponse)
def ocr_register_selection_endpoint(payload: OCRRegisterSelectionRequest):
    return register_selected_medications(payload)


@app.post("/ocr/interaction-check", response_model=OCRInteractionCheckResponse)
def ocr_interaction_check_endpoint(payload: OCRInteractionCheckRequest):
    return check_selected_medication_interactions(payload)


@app.post("/interactions", response_model=InteractionAnalysisResponse)
def analyze_interactions_endpoint(payload: InteractionAnalysisRequest):
    return analyze_interactions(user_id=payload.user_id, drug_names=payload.drug_names)



# =========================
# AI Medication Chat
# =========================
@app.post("/chat/medication-advice", response_model=MedicationAdviceChatResponse)
def medication_advice_chat_endpoint(payload: MedicationAdviceChatRequest):
    try:
        return generate_medication_advice(payload)
    except Exception as e:
        print(f"!!! 에러 발생: {e}")  # 👈 터미널에 에러 내용 출력
        raise e
