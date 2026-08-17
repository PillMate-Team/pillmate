from __future__ import annotations

import re
import tempfile
from pathlib import Path

import requests
from fastapi import HTTPException, UploadFile, status

from api_models import (
    OCRCandidateResponse,
    OCRInteractionCheckRequest,
    OCRInteractionCheckResponse,
    OCRMedicationCandidate,
    OCRRegisterSelectionRequest,
    OCRRegisterSelectionResponse,
)
from config import BACKEND_CORE_URL, CLOVA_SECRET, CLOVA_URL, DRUG_API_KEY, OPENAI_API_KEY, OPENAI_MODEL
from interaction_runner import run_interaction_pipeline
from services.ai_service import extract_drug_names
from services.drug_info_service import search_medications_from_api
from services.ocr_service import extract_text_from_image


_DOSAGE_SUFFIX_RE = re.compile(r"\s*\d+(\.\d+)?\s*(mg|g|mcg|ml|iu|밀리그램|마이크로그램|그램|밀리리터)\b.*$", re.IGNORECASE)

_DAILY_FREQUENCY_RE = re.compile(r"1일\s*(\d+)\s*회")
_END_DATE_RE = re.compile(r"복용완료일\s*[:：]?\s*(\d{4}-\d{2}-\d{2})")

_DEFAULT_TIMES_BY_FREQUENCY: dict[int, list[str]] = {
    1: ["09:00:00"],
    2: ["08:00:00", "20:00:00"],
    3: ["08:00:00", "13:00:00", "19:00:00"],
    4: ["07:00:00", "12:00:00", "17:00:00", "22:00:00"],
}


def _strip_dosage(name: str) -> str:
    return _DOSAGE_SUFFIX_RE.sub("", name).strip()


def _extract_daily_frequency(extracted_text: str) -> int:
    match = _DAILY_FREQUENCY_RE.search(extracted_text)
    if not match:
        return 1
    frequency = int(match.group(1))
    return frequency if 1 <= frequency <= 4 else 1


def _extract_end_date(extracted_text: str) -> str | None:
    match = _END_DATE_RE.search(extracted_text)
    return match.group(1) if match else None


def _time_of_day_for(hour: int) -> str:
    if 5 <= hour < 11:
        return "morning"
    if 11 <= hour < 16:
        return "afternoon"
    if 16 <= hour < 21:
        return "evening"
    return "night"


def _dedupe(values: list[str]) -> list[str]:
    result: list[str] = []
    for value in values:
        cleaned = str(value).strip()
        if cleaned and cleaned not in result:
            result.append(cleaned)
    return result


def _extract_candidate_drug_names(extracted_text: str) -> list[str]:
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="OPENAI_API_KEY is not configured.")

    try:
        drug_names = extract_drug_names(extracted_text, OPENAI_API_KEY, OPENAI_MODEL)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Drug name extraction failed: {exc}",
        ) from exc

    return _dedupe(drug_names)


def build_ocr_candidates_from_text(extracted_text: str, limit_per_drug: int = 5) -> OCRCandidateResponse:
    if not DRUG_API_KEY:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="DRUG_API_KEY is not configured.")

    detected_drug_names = _extract_candidate_drug_names(extracted_text)
    if not detected_drug_names:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No drug names were detected.")

    frequency_per_day = _extract_daily_frequency(extracted_text)
    end_date = _extract_end_date(extracted_text)

    candidates: list[OCRMedicationCandidate] = []
    seen_item_seq: set[str] = set()

    for drug_name in detected_drug_names:
        try:
            results = search_medications_from_api(drug_name, DRUG_API_KEY, limit=limit_per_drug)
            if not results:
                simplified_name = _strip_dosage(drug_name)
                if simplified_name and simplified_name != drug_name:
                    results = search_medications_from_api(simplified_name, DRUG_API_KEY, limit=limit_per_drug)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Drug candidate lookup failed for {drug_name}: {exc}",
            ) from exc

        for result in results:
            item_seq = str(result.get("ITEM_SEQ") or "").strip()
            if not item_seq or item_seq in seen_item_seq:
                continue
            seen_item_seq.add(item_seq)
            candidates.append(
                OCRMedicationCandidate(
                    source_drug_name=drug_name,
                    item_seq=item_seq,
                    drug_name=result.get("ITEM_NAME") or drug_name,
                    manufacturer=result.get("ENTP_NAME"),
                    efficacy=result.get("efcy_qesitm"),
                    warning=result.get("atpn_qesitm"),
                    frequency_per_day=frequency_per_day,
                    end_date=end_date,
                )
            )

    return OCRCandidateResponse(
        extracted_text=extracted_text,
        detected_drug_names=detected_drug_names,
        candidates=candidates,
    )


async def build_ocr_candidates_from_image(file: UploadFile, limit_per_drug: int = 5) -> OCRCandidateResponse:
    suffix = Path(file.filename or "upload.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_path = Path(temp_file.name)
        temp_file.write(await file.read())

    try:
        extracted_text = extract_text_from_image(str(temp_path), CLOVA_URL, CLOVA_SECRET)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"OCR failed: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)

    return build_ocr_candidates_from_text(extracted_text, limit_per_drug=limit_per_drug)


def _request_core(method: str, path: str, **kwargs) -> requests.Response:
    core_url = BACKEND_CORE_URL.rstrip("/")
    try:
        response = requests.request(method, f"{core_url}{path}", timeout=10, **kwargs)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"backend-core request failed: {exc}") from exc

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core request failed: {response.text}",
        )
    return response


def _fetch_existing_user_drug_names(user_id: int) -> list[str]:
    response = _request_core("GET", f"/users/{user_id}/medications")
    medications = response.json()
    names: list[str] = []
    for item in medications:
        medication = item.get("medication") if isinstance(item, dict) else None
        drug_name = medication.get("drug_name") if isinstance(medication, dict) else None
        if drug_name:
            names.append(str(drug_name))
    return _dedupe(names)


def _classify_interaction_risk(dur_warnings: list[str], ai_report: str | None, status_text: str = "") -> str:
    text = "\n".join(dur_warnings + [ai_report or "", status_text]).lower()
    if any(keyword in text for keyword in ("danger", "forbidden", "taboo", "금기", "위험", "prohbt")):
        return "risk"
    if dur_warnings or any(keyword in text for keyword in ("caution", "주의", "consult", "상담")):
        return "caution"
    return "safe"


def check_selected_medication_interactions(payload: OCRInteractionCheckRequest) -> OCRInteractionCheckResponse:
    existing_drug_names = _fetch_existing_user_drug_names(payload.user_id)
    new_drug_names = _dedupe([medication.drug_name for medication in payload.medications])
    checked_drug_names = _dedupe(existing_drug_names + new_drug_names)

    if len(checked_drug_names) < 2:
        return OCRInteractionCheckResponse(
            user_id=payload.user_id,
            existing_drug_names=existing_drug_names,
            new_drug_names=new_drug_names,
            checked_drug_names=checked_drug_names,
            risk_level="safe",
            status="not_enough_drugs_to_check",
            can_register=True,
            message="No existing medication combination needs interaction checking.",
        )

    try:
        result = run_interaction_pipeline(checked_drug_names, include_ai=True)
    except Exception as exc:
        return OCRInteractionCheckResponse(
            user_id=payload.user_id,
            existing_drug_names=existing_drug_names,
            new_drug_names=new_drug_names,
            checked_drug_names=checked_drug_names,
            risk_level="unknown",
            status="check_failed",
            can_register=False,
            message="Interaction check failed. Confirm with a pharmacist before registration.",
            error=str(exc),
        )

    dur_warnings = result["dur_warnings"]
    ai_report = result["ai_report"]
    risk_level = _classify_interaction_risk(dur_warnings, ai_report)
    can_register = risk_level != "risk"
    message = (
        "Potentially dangerous combination found. Registration should wait for clinician or pharmacist confirmation."
        if risk_level == "risk"
        else "Caution is recommended before registration."
        if risk_level == "caution"
        else "No official DUR warning was found for this combination."
    )

    return OCRInteractionCheckResponse(
        user_id=payload.user_id,
        existing_drug_names=existing_drug_names,
        new_drug_names=new_drug_names,
        checked_drug_names=result["drug_names"],
        item_codes={key: str(value) for key, value in result["item_codes"].items()},
        dur_warnings=dur_warnings,
        ai_report=ai_report,
        risk_level=risk_level,
        status="checked",
        can_register=can_register,
        message=message,
    )


def register_selected_medications(payload: OCRRegisterSelectionRequest) -> OCRRegisterSelectionResponse:
    if not payload.interaction_confirmed:
        check = check_selected_medication_interactions(
            OCRInteractionCheckRequest(user_id=payload.user_id, medications=payload.medications)
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "Interaction check must be shown to the user before registration.",
                "interaction_check": check.model_dump(),
            },
        )

    saved_medications: list[dict] = []

    for medication in payload.medications:
        response = _request_core(
            "POST",
            f"/users/{payload.user_id}/medications/from-external",
            json={
                "item_seq": medication.item_seq,
                "drug_name": medication.drug_name,
                "manufacturer": medication.manufacturer,
                "efficacy": medication.efficacy,
                "warning": medication.warning,
                "dosage": medication.dosage,
                "frequency": medication.frequency or f"하루 {medication.frequency_per_day}회",
                "end_date": medication.end_date,
            },
        )
        saved_medication = response.json()
        saved_medications.append(saved_medication)

        scheduled_times = _DEFAULT_TIMES_BY_FREQUENCY.get(medication.frequency_per_day, ["09:00:00"])
        for scheduled_time in scheduled_times:
            hour = int(scheduled_time.split(":")[0])
            _request_core(
                "POST",
                f"/users/{payload.user_id}/medication-schedules",
                json={
                    "user_medication_id": saved_medication["id"],
                    "time_of_day": _time_of_day_for(hour),
                    "scheduled_time": scheduled_time,
                    "meal_timing": "식후",
                    "enabled": True,
                },
            )

    return OCRRegisterSelectionResponse(
        user_id=payload.user_id,
        saved_count=len(saved_medications),
        saved_medications=saved_medications,
    )
