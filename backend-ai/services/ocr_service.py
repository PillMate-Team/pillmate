"""OCR analysis orchestration and medication summaries."""
from __future__ import annotations

import json
import tempfile
import time
import uuid
from pathlib import Path

import requests

from fastapi import HTTPException, UploadFile, status

from api_models import MedicationAnalysisItem, OCRAnalysisResponse
from config import (
    CLOVA_SECRET, CLOVA_URL, DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER,
    DRUG_API_KEY, OPENAI_API_KEY, OPENAI_MODEL,
)
from services.ai_service import extract_drug_names, summarize_medication
from services.db_service import save_pill_to_db
from services.drug_info_service import fetch_medication_detail, parse_medication_detail


def extract_text_from_image(image_path: str, clova_url: str, clova_secret: str) -> str:
    request_json = {
        "images": [{"format": "jpg", "name": "demo"}],
        "requestId": str(uuid.uuid4()),
        "version": "V2",
        "timestamp": int(round(time.time() * 1000)),
    }

    try:
        image_file = open(image_path, "rb")
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"'{image_path}' 파일을 찾을 수 없습니다.") from exc

    with image_file:
        files = [("file", image_file)]
        response = requests.post(
            clova_url,
            headers={"X-OCR-SECRET": clova_secret},
            data={"message": json.dumps(request_json).encode("UTF-8")},
            files=files,
            timeout=30,
        )

    response.raise_for_status()
    data = response.json()
    fields = data.get("images", [{}])[0].get("fields", [])
    return " ".join(field.get("inferText", "") for field in fields).strip()


async def extract_text_from_upload(
    file: UploadFile, *, error_prefix: str = "OCR 처리에 실패했습니다"
) -> str:
    suffix = Path(file.filename or "upload.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_path = Path(temp_file.name)
        temp_file.write(await file.read())

    try:
        extracted_text = extract_text_from_image(str(temp_path), CLOVA_URL, CLOVA_SECRET)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{error_prefix}: {exc}",
        ) from exc
    finally:
        temp_path.unlink(missing_ok=True)

    return extracted_text


def _build_medication_summary(drug_name: str) -> tuple[dict, str]:
    item = fetch_medication_detail(drug_name, DRUG_API_KEY)
    detail = parse_medication_detail(item)
    summary = summarize_medication(
        drug_name,
        detail["efficacy"],
        detail["warning"],
        OPENAI_API_KEY,
        OPENAI_MODEL,
    )
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"약 요약 생성에 실패했습니다: {drug_name}",
        )
    return detail, summary


def analyze_extracted_text(extracted_text: str, user_id: str | None = None, save_to_db: bool = False) -> OCRAnalysisResponse:
    try:
        drug_names = extract_drug_names(extracted_text, OPENAI_API_KEY, OPENAI_MODEL)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"약 이름 추출에 실패했습니다: {exc}",
        ) from exc

    if not drug_names:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="약 이름을 추출하지 못했습니다.")

    medications: list[MedicationAnalysisItem] = []
    for drug_name in drug_names:
        detail, summary = _build_medication_summary(drug_name)
        saved = False
        if save_to_db and user_id:
            save_pill_to_db(
                user_id,
                detail["item_seq"],
                drug_name,
                summary,
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                db_name=DB_NAME,
                port=DB_PORT,
            )
            saved = True

        medications.append(
            MedicationAnalysisItem(
                drug_name=drug_name,
                item_seq=detail["item_seq"],
                manufacturer=detail["entp_name"],
                efficacy=detail["efficacy"],
                warning=detail["warning"],
                summary=summary,
                saved_to_db=saved,
            )
        )

    return OCRAnalysisResponse(extracted_text=extracted_text, drug_names=drug_names, medications=medications)


async def analyze_uploaded_image(file: UploadFile, user_id: str | None = None, save_to_db: bool = False) -> OCRAnalysisResponse:
    extracted_text = await extract_text_from_upload(file)
    return analyze_extracted_text(extracted_text, user_id=user_id, save_to_db=save_to_db)
