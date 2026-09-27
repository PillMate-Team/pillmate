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
    MedicationAdviceLLMOutput,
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

ANSWER_SECTION_LABELS: tuple[tuple[str, str], ...] = (
    ("patient_status", "확인한 환자 상태"),
    ("cautions", "주의해야 할 점"),
    ("possible_ingredients_or_medicines", "일반적으로 고려할 수 있는 성분/약"),
    ("harmful_combinations", "피해야 할 약 또는 조합"),
    ("when_to_consult", "상담이 필요한 경우"),
)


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


def _extract_drug_names_from_text(text: str | None) -> list[str]:
    """Pull drug names out of arbitrary Korean text via GPT.

    Used both on the user's own message (what they're asking about) and on the
    model's own recommendation text (what it just suggested) — the allergy check
    needs to screen both, not just whatever the user happened to type.
    """
    if not text or not OPENAI_API_KEY:
        return []
    try:
        names = extract_drug_names(text, OPENAI_API_KEY, OPENAI_MODEL)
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


_IGNORED_PROFILE_VALUES = {"", "-", "미입력", "없음", "해당없음", "해당 없음"}


def _parse_registered_terms(raw_value: object) -> list[str]:
    """Split a user's free-text profile field (e.g. "아스피린, 견과류") into terms.

    Signup stores these as a single comma-separated string (see
    frontend/lib/features/auth/presentation/pages/signup_page.dart), and reports.py
    falls back to placeholder text like "미입력"/"없음" when nothing was entered —
    both are filtered out here so they never get treated as a real term to match on.
    """
    if not raw_value or not isinstance(raw_value, str):
        return []
    terms = []
    for part in raw_value.split(","):
        cleaned = part.strip()
        if cleaned and cleaned not in _IGNORED_PROFILE_VALUES and cleaned not in terms:
            terms.append(cleaned)
    return terms


def _check_allergy_conflicts(patient_context: dict, detected_drug_names: list[str]) -> list[str]:
    """Deterministically flag newly-discussed drugs against the user's registered
    allergies/chronic diseases, using each drug's official 식약처 주의사항/효능 text.

    This runs independently of the LLM and mirrors how `dur_warnings` are surfaced for
    drug-drug interactions: the result is returned to the client as-is (see
    MedicationAdviceDrugCheck.allergy_warnings), so a conflict is never lost just
    because the model's free-text answer happened not to mention it.
    """
    if not detected_drug_names:
        return []

    profile = patient_context.get("user_profile") or {}
    allergy_terms = _parse_registered_terms(profile.get("allergies"))
    chronic_terms = _parse_registered_terms(profile.get("chronic_diseases"))
    if not allergy_terms and not chronic_terms:
        return []

    warnings: list[str] = []
    for drug_name in detected_drug_names:
        try:
            item = fetch_medication_detail(drug_name)
            if item is None:
                # Chat-extracted names are casual ("타이레놀"), while this API needs the
                # exact registered product name ("타이레놀정500밀리그람(아세트아미노펜)").
                # Fall back to search to resolve one before giving up.
                candidates = search_medications_from_api(drug_name, limit=1)
                if candidates and candidates[0].get("ITEM_NAME"):
                    item = fetch_medication_detail(candidates[0]["ITEM_NAME"])
        except Exception:
            item = None
            lookup_failed = True
        else:
            lookup_failed = False

        if item is None:
            warnings.append(
                f"⚠️ [확인 불완전] '{drug_name}'의 공식 주의사항을 조회하지 못해 "
                "알레르기/기저질환 대조를 완료하지 못했습니다."
                if lookup_failed
                else f"⚠️ [확인 불완전] '{drug_name}'을(를) 공식 의약품 DB에서 찾지 못해 "
                "알레르기/기저질환 대조를 완료하지 못했습니다."
            )
            continue

        detail = parse_medication_detail(item)
        combined_text = f"{detail.get('efficacy', '')} {detail.get('warning', '')}"

        for term in allergy_terms:
            if term in combined_text:
                warnings.append(
                    f"🚨 [알레르기 주의] '{drug_name}'의 공식 주의사항에 등록하신 알레르기 "
                    f"키워드 '{term}'이(가) 포함되어 있습니다."
                )
        for term in chronic_terms:
            if term in combined_text:
                warnings.append(
                    f"🚨 [기저질환 주의] '{drug_name}'의 공식 주의사항에 등록하신 기저질환 "
                    f"관련 키워드 '{term}'이(가) 포함되어 있습니다."
                )

    return warnings


def _format_drug_check_for_prompt(drug_check: MedicationAdviceDrugCheck | None) -> str:
    if drug_check is None:
        return "No drug check was run."
    return json.dumps(drug_check.model_dump(), ensure_ascii=False, indent=2)


def _format_advice_answer(parsed: MedicationAdviceLLMOutput) -> str:
    """Render the model's guaranteed-structured output as display text.

    The bullet text is assembled here, in code, straight from fields the API already
    forced the model to fill (via OpenAI structured outputs / response_format). It is
    never re-derived by scanning the model's prose for literal section headers, so the
    model rewording, reordering or translating a header can no longer break this.
    """
    lines = []
    for field_name, label in ANSWER_SECTION_LABELS:
        value = getattr(parsed, field_name) or "특이사항 없음"
        lines.append(f"- {label}: {value}")
    return "\n".join(lines)


def _request_structured_advice(system_prompt: str, user_prompt: str) -> MedicationAdviceLLMOutput:
    """One structured-output call to GPT, with the refusal/empty-parse guards shared
    by both the initial answer and the allergy-conflict repair pass below."""
    try:
        completion = openai_client.chat.completions.parse(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            response_format=MedicationAdviceLLMOutput,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"복약 상담 답변 생성에 실패했습니다: {exc}",
        ) from exc

    message = completion.choices[0].message
    if message.refusal:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"복약 상담 답변이 거부되었습니다: {message.refusal}",
        )
    parsed = message.parsed
    if parsed is None:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="복약 상담 답변 생성에 실패했습니다.")
    return parsed


def _screen_recommended_drugs(
    patient_context: dict,
    parsed: MedicationAdviceLLMOutput,
    already_checked_drug_names: list[str],
) -> tuple[list[str], list[str]]:
    """Extract whatever drug/ingredient names the MODEL itself just recommended
    (not just what the user typed) and run the same deterministic allergy/chronic
    disease check on them.

    This matters for the common case the user actually described: they report a
    symptom ("머리가 아파요") without naming any drug at all, so `detected_drug_names`
    is empty — the drug only appears once GPT suggests one in
    `possible_ingredients_or_medicines`. Without this step, that suggestion was never
    screened against the user's registered allergies at all.
    """
    recommended = _extract_drug_names_from_text(parsed.possible_ingredients_or_medicines)
    new_names = [name for name in recommended if name not in already_checked_drug_names]
    conflicts = _check_allergy_conflicts(patient_context, new_names) if new_names else []
    return new_names, conflicts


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
    detected_drug_names = _extract_drug_names_from_text(payload.message)
    drug_check = _build_chat_drug_check(patient_context, detected_drug_names)
    allergy_warnings = _check_allergy_conflicts(patient_context, detected_drug_names)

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
2. 현재 복용 약, 알레르기, 기저질환, 현재 앓고 있는 질병/증상을 먼저 확인하고 답변에 반영합니다.
3. 전문의약품 임의 복용을 권하지 않습니다.
4. 위험 증상이 있으면 약 안내보다 병원 또는 약사 상담을 우선 권합니다.
5. 답변은 쉬운 한국어로 짧고 명확하게 작성합니다.
6. 이전 대화에서 이미 확인한 정보는 이어서 참고하되, 확실하지 않은 내용은 단정하지 않습니다.
7. 위험 증상 신호와 DUR/상호작용 확인 결과가 있으면 답변에 명확히 반영합니다.
8. [새로 언급된 약 확인 결과]의 allergy_warnings에 항목이 있으면, 이는 시스템이 이미 확정적으로 대조한 알레르기/기저질환 충돌이므로 cautions와 harmful_combinations에 반드시 반영합니다.
9. 마지막에는 의사 또는 약사 상담이 필요할 수 있음을 안내합니다.
10. 주어진 JSON 스키마의 각 필드를 채워서 답변합니다. 해당 사항이 없는 필드는 null로 둡니다.
"""
    user_prompt = f"""
[환자 상태 JSON]
{patient_context_text}

[최근 대화 기록]
{history_text}

[위험 증상 신호]
{danger_symptom_text}

[새로 언급된 약 확인 결과 (DUR/알레르기/기저질환 대조 포함)]
{drug_check_text}

[사용자 질문]
{payload.message}
"""

    if payload.save_history and session_id is not None:
        _save_chat_message_to_core(session_id, "user", payload.message)

    parsed = _request_structured_advice(system_prompt, user_prompt)

    # The user may never have named a drug at all (e.g. "머리가 아파요"), in which case
    # detected_drug_names is empty and allergy_warnings above never ran on anything.
    # The drug only exists once GPT proposes one here — so screen ITS suggestion too.
    recommended_names, recommendation_conflicts = _screen_recommended_drugs(
        patient_context, parsed, detected_drug_names
    )
    if recommendation_conflicts:
        # One repair round-trip: tell the model exactly what it got wrong and have it
        # try again, instead of silently shipping a conflicting recommendation with a
        # warning bolted on next to it.
        repair_prompt = (
            user_prompt
            + "\n\n[검증 실패 - 반드시 반영]\n"
            + "방금 추천하려던 아래 약/성분이 사용자의 등록된 알레르기·기저질환과 충돌합니다. "
            + "이 약/성분은 추천에서 제외하고, 안전한 대안으로 다시 답변하세요.\n"
            + "\n".join(recommendation_conflicts)
        )
        parsed = _request_structured_advice(system_prompt, repair_prompt)
        recommended_names, recommendation_conflicts = _screen_recommended_drugs(
            patient_context, parsed, detected_drug_names
        )

    all_allergy_warnings = allergy_warnings + recommendation_conflicts
    if drug_check is not None and all_allergy_warnings:
        drug_check.allergy_warnings = all_allergy_warnings

    answer = _format_advice_answer(parsed)

    if payload.save_history and session_id is not None:
        _save_chat_message_to_core(session_id, "assistant", answer)

    structured_answer = None
    if payload.include_structured_response:
        # parsed already matches MedicationAdviceCoreFields 1:1 (LLMOutput shares that
        # base with StructuredAnswer) — just add the two fields our own code computed.
        structured_answer = MedicationAdviceStructuredAnswer(
            **parsed.model_dump(),
            danger_symptoms=danger_symptoms,
            detected_drug_names=detected_drug_names,
        )

    return MedicationAdviceChatResponse(
        user_id=resolved_user_id,
        session_id=session_id,
        answer=answer,
        safety_notice=SAFETY_NOTICE,
        danger_symptoms=danger_symptoms,
        drug_check=drug_check,
        structured_answer=structured_answer,
    )
 
