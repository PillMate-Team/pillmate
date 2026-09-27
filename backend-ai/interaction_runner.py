from __future__ import annotations

import argparse
import sys

from services.interaction_service import run_interaction_pipeline


DEFAULT_DRUGS = ["타이레놀정", "아모잘탄정"]


def _configure_console_output() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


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
