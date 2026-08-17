from __future__ import annotations
 
import json
import tempfile
from pathlib import Path
 
import pymysql
import requests
from fastapi import HTTPException, UploadFile, status
from openai import OpenAI
 
from api_models import (
    DrugSearchResult,
    InteractionAnalysisResponse,
    MedicationAdviceDrugCheck,
    MedicationAdviceChatRequest,
    MedicationAdviceChatResponse,
    MedicationAdviceSafetySignal,
    MedicationAdviceStructuredAnswer,
    MedicationAnalysisItem,
    OCRAnalysisResponse,
)
from config import (
    BACKEND_CORE_URL,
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

SAFETY_NOTICE = "PillMate 답변은 진단이나 처방이 아닌 복약 상담 보조 정보입니다. 증상이 심하거나 복용 전 불안한 점이 있으면 의사 또는 약사와 상담하세요."
DANGER_SYMPTOM_RULES: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("breathing_difficulty", ("숨이 안", "숨쉬기", "호흡곤란", "호흡 곤란", "쌕쌕", "목이 붓"), "호흡 곤란은 즉시 진료가 필요한 증상일 수 있습니다."),
    ("chest_pain", ("가슴 통증", "흉통", "가슴이 아", "가슴 답답"), "가슴 통증이나 심한 답답함은 응급 평가가 필요할 수 있습니다."),
    ("severe_allergy", ("두드러기", "얼굴 붓", "입술 붓", "혀 붓", "아나필락", "전신 발진"), "알레르기 반응이 의심되면 즉시 의료진에게 확인해야 합니다."),
    ("bleeding", ("피 토", "혈변", "검은 변", "소변에 피", "출혈", "멍이 계속"), "출혈 증상은 약물 영향일 수 있어 빠른 상담이 필요합니다."),
    ("neurologic", ("의식", "실신", "마비", "말이 어눌", "경련", "발작"), "신경학적 이상 증상은 응급 상황일 수 있습니다."),
    ("high_fever", ("고열", "열이 39", "열이 계속", "심한 오한"), "고열이 지속되면 감염이나 약물 이상반응 확인이 필요합니다."),
    ("severe_pain", ("참기 힘든 통증", "극심한 통증", "심한 복통", "심한 두통"), "심한 통증은 원인 확인이 우선입니다."),
)

ANSWER_SECTION_KEYS = {
    "patient_status": ("확인한 환자 상태", "?뺤씤???섏옄 ?곹깭"),
    "cautions": ("주의해야 할 점", "二쇱쓽?댁빞 ????"),
    "possible_ingredients_or_medicines": ("일반적으로 고려 가능한 성분/약", "?쇰컲?곸쑝濡?怨좊젮?????덈뒗 ?깅텇/??"),
    "harmful_combinations": ("피해야 할 성분 또는 조합", "?쇳빐???????먮뒗 議고빀"),
    "when_to_consult": ("상담이 필요한 경우", "?곷떞???꾩슂??寃쎌슦"),
}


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

    return [
        DrugSearchResult(
            item_seq=str(result.get("ITEM_SEQ") or ""),
            drug_name=result.get("ITEM_NAME") or "",
            manufacturer=result.get("ENTP_NAME"),
            efficacy=result.get("efcy_qesitm"),
            warning=result.get("atpn_qesitm"),
        )
        for result in results
        if result.get("ITEM_SEQ")
    ]
 
 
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


def _fetch_patient_context_from_core(user_id: int | str) -> dict:
    core_url = BACKEND_CORE_URL.rstrip("/")
    try:
        response = requests.get(f"{core_url}/api/reports/ai-context/{user_id}", timeout=10)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core 환자 컨텍스트 조회에 실패했습니다: {exc}",
        ) from exc

    if response.status_code == 404:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core 환자 컨텍스트 조회 실패: {response.text}",
        )

    return response.json()


def _request_core(method: str, path: str, **kwargs) -> requests.Response:
    core_url = BACKEND_CORE_URL.rstrip("/")
    try:
        response = requests.request(method, f"{core_url}{path}", timeout=10, **kwargs)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core 요청에 실패했습니다: {exc}",
        ) from exc

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core 요청 실패: {response.text}",
        )
    return response


def _create_chat_session_in_core(user_id: int | str, title: str | None = None) -> int:
    response = _request_core(
        "POST",
        "/chat/sessions",
        json={"user_id": int(user_id), "title": title},
    )
    return int(response.json()["id"])


def _fetch_chat_session_from_core(session_id: int) -> dict:
    return _request_core("GET", f"/chat/sessions/{session_id}").json()


def _save_chat_message_to_core(session_id: int, role: str, content: str) -> None:
    _request_core(
        "POST",
        f"/chat/sessions/{session_id}/messages",
        json={"role": role, "content": content},
    )


def _build_session_title(message: str) -> str:
    title = message.strip().replace("\n", " ")
    return title[:40] if title else "복약 상담"


def _is_placeholder_context(patient_context: dict) -> bool:
    if not patient_context:
        return True
    return all(key.startswith("additionalProp") for key in patient_context)


def _clean_conversation_history(conversation_history: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        item
        for item in conversation_history
        if item and not all(key.startswith("additionalProp") for key in item)
    ]


def _detect_danger_symptoms(message: str) -> list[MedicationAdviceSafetySignal]:
    normalized = message.lower()
    signals: list[MedicationAdviceSafetySignal] = []
    for code, keywords, guidance in DANGER_SYMPTOM_RULES:
        if any(keyword.lower() in normalized for keyword in keywords):
            signals.append(MedicationAdviceSafetySignal(keyword=code, guidance=guidance))
    return signals


def _extract_drug_names_from_message(message: str) -> list[str]:
    if not OPENAI_API_KEY:
        return []
    try:
        names = extract_drug_names(message, OPENAI_API_KEY, OPENAI_MODEL)
    except Exception:
        return []

    deduped: list[str] = []
    for name in names:
        cleaned = str(name).strip()
        if cleaned and cleaned not in deduped:
            deduped.append(cleaned)
    return deduped


def _extract_existing_drug_names(patient_context: dict) -> list[str]:
    names: list[str] = []
    current_medications = patient_context.get("current_medications") or []
    if isinstance(current_medications, list):
        for item in current_medications:
            name = item.get("name") if isinstance(item, dict) else item
            cleaned = str(name).strip() if name else ""
            if cleaned and cleaned != "-" and cleaned not in names:
                names.append(cleaned)
    return names


def _build_chat_drug_check(patient_context: dict, detected_drug_names: list[str]) -> MedicationAdviceDrugCheck | None:
    existing_drug_names = _extract_existing_drug_names(patient_context)
    if not detected_drug_names:
        return MedicationAdviceDrugCheck(
            detected_drug_names=[],
            existing_drug_names=existing_drug_names,
            checked_drug_names=[],
            status="no_new_drug_detected",
        )

    checked_drug_names = existing_drug_names[:]
    for name in detected_drug_names:
        if name not in checked_drug_names:
            checked_drug_names.append(name)

    if len(checked_drug_names) < 2:
        return MedicationAdviceDrugCheck(
            detected_drug_names=detected_drug_names,
            existing_drug_names=existing_drug_names,
            checked_drug_names=checked_drug_names,
            status="not_enough_drugs_to_check",
        )

    try:
        result = run_interaction_pipeline(checked_drug_names, include_ai=True)
    except Exception as exc:
        return MedicationAdviceDrugCheck(
            detected_drug_names=detected_drug_names,
            existing_drug_names=existing_drug_names,
            checked_drug_names=checked_drug_names,
            status="check_failed",
            error=str(exc),
        )

    return MedicationAdviceDrugCheck(
        detected_drug_names=detected_drug_names,
        existing_drug_names=existing_drug_names,
        checked_drug_names=result["drug_names"],
        item_codes={key: str(value) for key, value in result["item_codes"].items()},
        dur_warnings=result["dur_warnings"],
        ai_report=result["ai_report"],
        status="checked",
    )


def _format_drug_check_for_prompt(drug_check: MedicationAdviceDrugCheck | None) -> str:
    if drug_check is None:
        return "No drug check was run."
    return json.dumps(drug_check.model_dump(), ensure_ascii=False, indent=2)


def _parse_structured_answer(
    answer: str,
    danger_symptoms: list[MedicationAdviceSafetySignal],
    detected_drug_names: list[str],
) -> MedicationAdviceStructuredAnswer:
    values: dict[str, str | None] = {key: None for key in ANSWER_SECTION_KEYS}
    current_key: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        if current_key:
            values[current_key] = "\n".join(buffer).strip() or None

    for raw_line in answer.splitlines():
        line = raw_line.strip()
        matched_key = None
        for key, labels in ANSWER_SECTION_KEYS.items():
            if any(label in line for label in labels):
                matched_key = key
                break
        if matched_key:
            flush()
            current_key = matched_key
            _, _, remainder = line.partition(":")
            buffer = [remainder.strip()] if remainder.strip() else []
        elif current_key:
            buffer.append(raw_line)
    flush()

    return MedicationAdviceStructuredAnswer(
        patient_status=values["patient_status"],
        cautions=values["cautions"],
        possible_ingredients_or_medicines=values["possible_ingredients_or_medicines"],
        harmful_combinations=values["harmful_combinations"],
        when_to_consult=values["when_to_consult"],
        danger_symptoms=danger_symptoms,
        detected_drug_names=detected_drug_names,
    )


def generate_medication_advice(payload: MedicationAdviceChatRequest) -> MedicationAdviceChatResponse:
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="OPENAI_API_KEY가 설정되지 않았습니다.")

    session_id = payload.session_id
    resolved_user_id = payload.user_id
    stored_history: list[dict[str, str]] = []

    if payload.save_history and session_id is not None:
        session = _fetch_chat_session_from_core(session_id)
        if resolved_user_id is not None and int(resolved_user_id) != int(session["user_id"]):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="session_id와 user_id가 서로 다른 사용자입니다.",
            )
        resolved_user_id = resolved_user_id or session.get("user_id")
        stored_history = [
            {"role": item["role"], "content": item["content"]}
            for item in session.get("messages", [])
            if item.get("role") in {"user", "assistant", "system"} and item.get("content")
        ]

    patient_context = payload.patient_context
    if _is_placeholder_context(patient_context):
        if resolved_user_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="patient_context가 없으면 user_id가 필요합니다.",
            )
        patient_context = _fetch_patient_context_from_core(resolved_user_id)

    danger_symptoms = _detect_danger_symptoms(payload.message)
    detected_drug_names = _extract_drug_names_from_message(payload.message)
    drug_check = _build_chat_drug_check(patient_context, detected_drug_names)

    if payload.save_history:
        if session_id is None:
            if resolved_user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="save_history가 true이면 user_id가 필요합니다.",
                )
            session_id = _create_chat_session_in_core(resolved_user_id, title=_build_session_title(payload.message))

    patient_context_text = json.dumps(patient_context, ensure_ascii=False, indent=2)
    request_history = _clean_conversation_history(payload.conversation_history)
    conversation_history = stored_history + request_history
    history_text = json.dumps(conversation_history[-8:], ensure_ascii=False, indent=2)
    danger_symptom_text = json.dumps(
        [item.model_dump() for item in danger_symptoms],
        ensure_ascii=False,
        indent=2,
    )
    drug_check_text = _format_drug_check_for_prompt(drug_check)

    system_prompt = """
당신은 PillMate의 복약 상담 보조 AI입니다.
사용자의 환자 상태 JSON과 대화 내용을 참고해 일반적인 의약품 정보와 주의사항을 안내합니다.

중요 규칙:
1. 진단하거나 처방하지 않습니다.
2. 현재 복용 약, 알레르기, 기저질환, 현재 앓고 있는 질병/증상을 먼저 확인합니다.
3. 전문의약품 임의 복용을 권하지 않습니다.
4. 위험 증상이 있으면 약 안내보다 병원 또는 약사 상담을 우선 권합니다.
5. 답변은 쉬운 한국어로 짧고 명확하게 작성합니다.
6. 답변 형식의 제목은 바꾸거나 생략하지 않습니다.
7. 이전 대화에서 이미 확인한 정보는 이어서 참고하되, 확실하지 않은 내용은 단정하지 않습니다.
8. 마지막에는 의사 또는 약사 상담이 필요할 수 있음을 안내합니다.
9. 위험 증상 신호와 DUR/상호작용 확인 결과가 있으면 답변에 명확히 반영합니다.
"""
    user_prompt = f"""
[환자 상태 JSON]
{patient_context_text}

[최근 대화 기록]
{history_text}

[위험 증상 신호]
{danger_symptom_text}

[새로 언급된 약과 DUR 확인 결과]
{drug_check_text}

[사용자 질문]
{payload.message}

아래 형식으로 답변하세요.
- 확인한 환자 상태:
- 주의해야 할 점:
- 일반적으로 고려할 수 있는 성분/약:
- 피해야 할 약 또는 조합:
- 상담이 필요한 경우:
"""

    if payload.save_history and session_id is not None:
        _save_chat_message_to_core(session_id, "user", payload.message)

    try:
        response = openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"복약 상담 답변 생성에 실패했습니다: {exc}",
        ) from exc

    answer = response.choices[0].message.content
    if not answer:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="복약 상담 답변이 비어 있습니다.")

    if payload.save_history and session_id is not None:
        _save_chat_message_to_core(session_id, "assistant", answer)

    structured_answer = None
    if payload.include_structured_response:
        structured_answer = _parse_structured_answer(answer, danger_symptoms, detected_drug_names)

    return MedicationAdviceChatResponse(
        user_id=resolved_user_id,
        session_id=session_id,
        answer=answer,
        safety_notice=SAFETY_NOTICE,
        danger_symptoms=danger_symptoms,
        drug_check=drug_check,
        structured_answer=structured_answer,
    )
 
