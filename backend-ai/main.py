from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from api_models import InteractionAnalysisRequest, InteractionAnalysisResponse, OCRAnalysisResponse, TextAnalysisRequest
from api_services import analyze_extracted_text, analyze_interactions, analyze_uploaded_image


app = FastAPI(title="PillMate Backend AI", version="0.1.0")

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


@app.post("/analyze/image", response_model=OCRAnalysisResponse)
async def analyze_image_endpoint(
    file: UploadFile = File(...),
    user_id: str | None = Form(default=None),
    save_to_db: bool = Form(default=False),
):
    return await analyze_uploaded_image(file, user_id=user_id, save_to_db=save_to_db)


@app.post("/analyze/text", response_model=OCRAnalysisResponse)
def analyze_text_endpoint(payload: TextAnalysisRequest):
    return analyze_extracted_text(
        payload.extracted_text,
        user_id=payload.user_id,
        save_to_db=payload.save_to_db,
    )


@app.post("/interactions", response_model=InteractionAnalysisResponse)
def analyze_interactions_endpoint(payload: InteractionAnalysisRequest):
    return analyze_interactions(user_id=payload.user_id, drug_names=payload.drug_names)
