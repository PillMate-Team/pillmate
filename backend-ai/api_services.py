from __future__ import annotations
 
import tempfile
from pathlib import Path
 
import pymysql
from fastapi import HTTPException, UploadFile, status
from openai import OpenAI
 
from api_models import DrugSearchResult, InteractionAnalysisResponse, MedicationAnalysisItem, OCRAnalysisResponse
from config import (
    CLOVA_SECRET,
    CLOVA_URL,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
    DRUG_API_KEY,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from services.ai_service import extract_drug_names, summarize_medication
from services.db_service import save_pill_to_db
from services.drug_info_service import fetch_medication_detail, parse_medication_detail, search_medications_from_api
from interaction_runner import run_interaction_pipeline
from services.ocr_service import extract_text_from_image
 
openai_client = OpenAI(api_key=OPENAI_API_KEY)


def search_drugs(query: str, limit: int = 10) -> list[DrugSearchResult]:
    keyword = query.strip()
    if not keyword:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="검색어가 필요합니다.")

    if not DRUG_API_KEY:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="DRUG_API_KEY가 설정되지 않았습니다.")

    try:
        results = search_medications_from_api(keyword, DRUG_API_KEY, limit=limit)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"약 검색에 실패했습니다: {exc}",
        ) from exc

    return [DrugSearchResult(**result) for result in results]
 
 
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
    suffix = Path(file.filename or "upload.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_path = Path(temp_file.name)
        temp_file.write(await file.read())
 
    try:
        extracted_text = extract_text_from_image(str(temp_path), CLOVA_URL, CLOVA_SECRET)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OCR 처리에 실패했습니다: {exc}",
        ) from exc
    finally:
        temp_path.unlink(missing_ok=True)
 
    return analyze_extracted_text(extracted_text, user_id=user_id, save_to_db=save_to_db)
 
 
def get_user_pills(user_id: str) -> list[str]:
    conn = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        port=DB_PORT,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT m.drug_name
                FROM pill_boxes pb
                JOIN medications m ON pb.item_seq = m.item_seq
                WHERE pb.user_id = %s
                ORDER BY pb.id ASC
                """,
                (user_id,),
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()
 
 
def build_interaction_report(drug_names: list[str], dur_results: list[str]) -> str:
    dur_text = "\n".join(dur_results) if dur_results else "식약처 DUR 공식 경고는 없습니다."
    prompt = f"""
당신은 복약 상담을 돕는 전문 AI 약사입니다.
사용자가 복용 중인 약 목록은 다음과 같습니다: {", ".join(drug_names)}
 
아래의 식약처 DUR 결과를 최우선 근거로 사용해, 일반인이 이해하기 쉬운 한국어로 설명해주세요.
 
[식약처 DUR 결과]
{dur_text}
 
다음 형식으로 답변해주세요.
1. 약 조합 요약
2. 상호작용 위험도
3. 복용 시 주의사항
"""
    try:
        response = openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "당신은 복약 상담을 돕는 전문 AI 약사입니다."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"상호작용 리포트 생성에 실패했습니다: {exc}",
        ) from exc
 
    content = response.choices[0].message.content
    if not content:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="상호작용 리포트가 비어 있습니다.")
    return content
 
 
def analyze_interactions(user_id: str | None = None, drug_names: list[str] | None = None) -> InteractionAnalysisResponse:
    resolved_drug_names = [name for name in (drug_names or []) if name.strip()]
    if not resolved_drug_names:
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="user_id 또는 drug_names 중 하나는 필요합니다.",
            )
        resolved_drug_names = get_user_pills(user_id)
 
    if len(resolved_drug_names) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="상호작용 분석에는 최소 2개 이상의 약 이름이 필요합니다.",
        )
 
    try:
        result = run_interaction_pipeline(resolved_drug_names, include_ai=True)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"상호작용 분석에 실패했습니다: {exc}",
        ) from exc

    return InteractionAnalysisResponse(
        drug_names=result["drug_names"],
        item_codes=result["item_codes"],
        dur_warnings=result["dur_warnings"],
        ai_report=result["ai_report"] or "",
    )
 
