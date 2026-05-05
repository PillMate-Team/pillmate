from __future__ import annotations

import argparse
import sys

from config import DRUG_API_KEY, OPENAI_API_KEY, OPENAI_MODEL
from services.ai_service import dur_ai
from services.get_item_seq import get_item_codes_from_api
from services.interaction_engine import analyze_interaction, check_dur_api


DEFAULT_DRUGS = ["타이레놀정", "아모잘탄정"]


def _configure_console_output() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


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

    return {
        "drug_names": cleaned_drug_names,
        "item_codes": item_codes,
        "dur_warnings": dur_warnings,
        "ai_report": ai_report,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PillMate 약물 상호작용 분석 파이프라인 실행기")
    parser.add_argument(
        "drug_names",
        nargs="*",
        help="분석할 약 이름 목록. 생략하면 기본 샘플 약을 사용합니다.",
    )
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="OpenAI 위험도 판별을 건너뛰고 DUR 조회/비교까지만 실행합니다.",
    )
    return parser.parse_args()


def main() -> None:
    _configure_console_output()
    args = parse_args()
    drug_names = args.drug_names or DEFAULT_DRUGS
    result = run_interaction_pipeline(drug_names, include_ai=not args.no_ai)

    print("\n[최종 요약]")
    print(f"품목코드: {result['item_codes']}")
    print(f"DUR 경고 수: {len(result['dur_warnings'])}")


if __name__ == "__main__":
    main()
