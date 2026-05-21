import sys

from config import CLOVA_SECRET, CLOVA_URL, IMAGE_PATH
from services.ocr_registration_service import build_ocr_candidates_from_text
from services.ocr_service import extract_text_from_image


def _configure_console_output() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main() -> None:
    _configure_console_output()
    print("=" * 60)
    print("PillMate OCR Registration Candidate Runner")
    print("=" * 60)

    try:
        extracted_text = extract_text_from_image(IMAGE_PATH, CLOVA_URL, CLOVA_SECRET)
    except FileNotFoundError:
        print(f"Image file not found: {IMAGE_PATH}")
        return
    except Exception as exc:
        print(f"OCR failed: {exc}")
        return

    print(f"OCR extracted {len(extracted_text)} characters.")

    try:
        result = build_ocr_candidates_from_text(extracted_text)
    except Exception as exc:
        print(f"Candidate extraction failed: {exc}")
        return

    print("\nDetected drug names:")
    for drug_name in result.detected_drug_names:
        print(f"- {drug_name}")

    print("\nRegistration candidates:")
    for candidate in result.candidates:
        print(f"- [{candidate.item_seq}] {candidate.drug_name} / {candidate.manufacturer or '-'}")

    print("\nSelect candidates in the app, then save through /ocr/register-selection.")


if __name__ == "__main__":
    main()
