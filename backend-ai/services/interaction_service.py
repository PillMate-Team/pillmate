"""DUR lookup, combination checking and interaction analysis."""
from __future__ import annotations

import re
import time

import requests
from fastapi import HTTPException, status

from api_models import InteractionAnalysisResponse
from config import DRUG_API_KEY, OPENAI_API_KEY, OPENAI_MODEL
from services.ai_service import dur_ai
from services.db_service import get_user_pills
from services.drug_info_service import get_item_codes_from_api


DUR_URL = "https://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03"


def fetch_dur_interactions(item_seq: str, api_key: str, max_retries: int = 3, retry_delay: float = 1.5,mixture_ingr: str = "") -> list[dict]:
    params = {
        "serviceKey": api_key,
        "pageNo": "1",
        "numOfRows": "100",
        "type": "json",
        "itemSeq": item_seq,
        "MIXTURE_INGR_KOR_NAME": mixture_ingr
    }
    
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(DUR_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
 
            if data.get("header", {}).get("resultCode") != "00" or data.get("body", {}).get("totalCount", 0) == 0:
                return []
            return data.get("body", {}).get("items", [])
        except requests.HTTPError as exc:
            last_error = exc
            status_code = exc.response.status_code if exc.response is not None else None
            if status_code and 500 <= status_code < 600 and attempt < max_retries:
                time.sleep(retry_delay * attempt)
                continue
            raise
        except requests.RequestException as exc:
            last_error = exc
            if attempt < max_retries:
                time.sleep(retry_delay * attempt)
                continue
            raise
 
    if last_error:
        raise last_error
    return []


def analyze_interaction(drug_list: list[str], item_codes: dict[str, int]) -> None:
    print("\n📋 약별 병용금기 성분 목록")
    print("=" * 40)
    
    for drug_name, item_seq in item_codes.items():
        items = fetch_dur_interactions(item_seq, DRUG_API_KEY)
        forbidden = set(
            item.get("MIXTURE_INGR_KOR_NAME", "")
            for item in items
            if item.get("MIXTURE_INGR_KOR_NAME")
        )
        if forbidden:
            print(f"  ⚠️ {drug_name}: {', '.join(forbidden)}")
        else:
            print(f"  ✅ {drug_name}: 병용금기 없음")


def check_dur_api(item_codes: dict[str, int], api_key: str) -> list[str]:
    print("\n🌐 병용금기 데이터를 조회 중...")
    dur_warnings: list[str] = []
    dur_lookup_cache: dict[int, list[dict]] = {}
    drug_names = list(item_codes.keys())
    had_failure = False
 
    for i in range(len(drug_names)):
        for j in range(i + 1, len(drug_names)):
            drug_a = drug_names[i]
            drug_b = drug_names[j]
            seq_a = item_codes[drug_a]
            seq_b = item_codes[drug_b]
 
            try:
                if seq_a not in dur_lookup_cache:
                    dur_lookup_cache[seq_a] = fetch_dur_interactions(seq_a, api_key)
                items = dur_lookup_cache[seq_a]
                for item in items:
                    if str(item.get("MIXTURE_ITEM_SEQ")) == str(seq_b):
                        reason = item.get("PROHBT_CONTENT", "병용 시 부작용 우려")
                        dur_warnings.append(f"🚨 [식약처 DUR 경고] {drug_a} + {drug_b}: {reason}")
                        print(f"  ⚠️ DUR 금기 발견: {drug_a} & {drug_b}")
                        break
            except Exception as exc:
                had_failure = True
                print(f"  ❌ DUR 조회 실패: {drug_a} / {drug_b}: {exc}")
                dur_warnings.append(
                    f"⚠️ [DUR 조회 불완전] {drug_a} + {drug_b} 조합은 공공 API 오류로 공식 병용금기 확인을 완료하지 못했습니다."
                )
 
    if not dur_warnings:
        print("  ✔️ DUR 공공데이터 상 병용금기 조합은 없습니다.")
        
    elif had_failure:
        print("  ⚠️ 일부 조합은 DUR 공공 API 오류로 공식 확인이 완전하지 않습니다.")

        
    return dur_warnings


_RISK_ORDER = {"safe": 0, "caution": 1, "risk": 2}
_RISK_TAG_PATTERN = re.compile(r"^\s*\**\s*RISK\s*[:：]\s*\**\s*(위험|주의|안전)", re.IGNORECASE)
_RISK_TAG_TO_LEVEL = {"위험": "risk", "주의": "caution", "안전": "safe"}


def parse_risk_level(dur_warnings: list[str], ai_report: str | None) -> tuple[str, str | None]:
    """AI 리포트 첫 줄의 RISK 태그와 DUR 결과로 risk_level(safe/caution/risk)을 정한다.

    문장 속 '위험'/'주의' 단어를 찾는 방식은 AI가 기준 문장을 그대로 따라 쓰면
    항상 경고로 판정되므로, 태그 한 줄만 읽는다. 반환되는 리포트에서는 태그 줄을 제거한다.
    """
    # 식약처 DUR 병용금기는 공식 근거이므로 AI 판단보다 우선한다.
    if any("[식약처 DUR 경고]" in warning for warning in dur_warnings):
        floor = "risk"
    elif dur_warnings:
        floor = "caution"  # DUR 조회 불완전 등
    else:
        floor = "safe"

    if ai_report is None:
        return floor, None

    lines = ai_report.strip().splitlines()
    ai_level = None
    for index, line in enumerate(lines):
        match = _RISK_TAG_PATTERN.match(line)
        if match:
            ai_level = _RISK_TAG_TO_LEVEL[match.group(1)]
            lines.pop(index)
            break
    cleaned_report = "\n".join(lines).strip()

    # 태그를 못 읽으면 안전하다고 단정하지 않고 '주의'로 둔다.
    if ai_level is None:
        ai_level = "caution"

    level = ai_level if _RISK_ORDER[ai_level] >= _RISK_ORDER[floor] else floor
    return level, cleaned_report


def run_interaction_pipeline(drug_names: list[str], *, include_ai: bool = True) -> dict:
    cleaned_drug_names = [name.strip() for name in drug_names if name.strip()]
    if len(cleaned_drug_names) < 2:
        raise ValueError("상호작용 분석에는 약 이름이 최소 2개 필요합니다.")

    if not DRUG_API_KEY:
        raise RuntimeError("DRUG_API_KEY가 비어 있습니다. backend-ai/.env를 확인해주세요.")

    print("\n[입력 약 목록]")
    for drug_name in cleaned_drug_names:
        print(f"- {drug_name}")

    item_codes = get_item_codes_from_api(cleaned_drug_names, DRUG_API_KEY)
    if len(item_codes) < 2:
        raise RuntimeError("품목코드를 2개 이상 찾지 못해 상호작용 분석을 진행할 수 없습니다.")

    analyze_interaction(cleaned_drug_names, item_codes)
    dur_warnings = check_dur_api(item_codes, DRUG_API_KEY)

    ai_report = None
    if include_ai:
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY가 비어 있습니다. backend-ai/.env를 확인해주세요.")

        print("\n[AI 위험도 판별]")
        ai_report = dur_ai(
            cleaned_drug_names,
            "\n".join(dur_warnings),
            item_codes,
            OPENAI_API_KEY,
            OPENAI_MODEL,
        )
        print(ai_report)

    risk_level, ai_report = parse_risk_level(dur_warnings, ai_report)

    return {
        "drug_names": cleaned_drug_names,
        "item_codes": item_codes,
        "dur_warnings": dur_warnings,
        "ai_report": ai_report,
        "risk_level": risk_level,
    }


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
        risk_level=result.get("risk_level")
        or parse_risk_level(result["dur_warnings"], result["ai_report"])[0],
    )
