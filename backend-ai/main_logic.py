import sys

from config import (
    CLOVA_SECRET,
    CLOVA_URL,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
    DEFAULT_USER_ID,
    DRUG_API_KEY,
    IMAGE_PATH,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from services.ai_service import extract_drug_names, summarize_medication,dur_ai
from services.db_service import save_pill_to_db
from services.drug_info_service import fetch_medication_detail, parse_medication_detail, print_medication_detail
from services.ocr_service import extract_text_from_image
from services.interaction_engine import check_dur_api,analyze_interaction

def _configure_console_output() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ==========================================
# 🚀 PillMate 메인 파이프라인
# ==========================================
def main():
    _configure_console_output()
    print("=" * 60)
    print("💊 PillMate Core Engine (ChatGPT + DB 연동 에디션)")
    print("=" * 60)
    
    # --------------------------------------------------
    # 🔄 [1단계] 네이버 클로바 OCR
    # --------------------------------------------------
    print("\n🔄 [1단계] 네이버 클로바 OCR이 사진을 읽고 있습니다...")
    try:
        extracted_text = extract_text_from_image(IMAGE_PATH, CLOVA_URL, CLOVA_SECRET)
    except FileNotFoundError:
        print(f"❌ '{IMAGE_PATH}' 파일을 찾을 수 없습니다.")
        return
    except Exception as exc:
        print(f"❌ OCR 통신 실패: {exc}")
        return

    print(f"✔️ OCR 추출 완료 (총 {len(extracted_text)}자 확보)")
    # --------------------------------------------------
    # 🧠 [2단계] ChatGPT: 약 이름 추출
    # --------------------------------------------------
    print("\n🧠 [2단계] ChatGPT가 약 이름을 골라내고 있습니다...")
    try:
        drug_list = extract_drug_names(extracted_text, OPENAI_API_KEY, OPENAI_MODEL)
        
    except Exception as exc:
        print(f"❌ 약 이름 추출 실패: {exc}")
        return

    if not drug_list:
        print("❌ 약 이름 추출 실패. 프로그램을 종료합니다.")
        return

    print(f"✔️ ChatGPT 추출 성공! 목록: {drug_list}")

    # --------------------------------------------------
    # 📡 [3 & 4단계] 식약처 데이터 조회, AI 요약 및 DB 저장
    # --------------------------------------------------
    print("\n📡 [3단계] 약물 정보 분석 및 DB 저장 시작...")
    item_codes = {}

    for drug_name in drug_list:
        print(f"\n=========================================")
        print(f"🔍 타겟: [ {drug_name} ]")

        final_summary = ""
        item_seq = None

        try:
            item = fetch_medication_detail(drug_name, DRUG_API_KEY)
            detail = parse_medication_detail(item)
            item_seq = detail["item_seq"]
            item_codes[drug_name] = item_seq  
            print_medication_detail(detail)

            if detail["efficacy"] != "정보 없음":
                print("    ✨ 식약처 데이터를 ChatGPT가 요약 중...")
            else:
                print("    ⚠️ [식약처 원본 효능 비어있음 또는 정보 없음] AI 약사 등판...")

            final_summary = summarize_medication(
                drug_name,
                detail["efficacy"],
                detail["warning"],
                OPENAI_API_KEY,
                OPENAI_MODEL,
            ) or ""
        except Exception as exc:
            print(f"    ❌ 데이터 처리 에러: {exc}")

        # ==========================================
        # 💾 [핵심!] 결과가 나왔다면 출력하고 DB에 저장!
        # ==========================================
        if final_summary:
            print(f"\n{final_summary}")

            save_pill_to_db(
                DEFAULT_USER_ID,
                item_seq,
                drug_name,
                final_summary,
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                db_name=DB_NAME,
                port=DB_PORT,
            )
    # ==========================================
    # 🚀  약물 상호작용 분석 (DUR)
    print("\n🔍 [4단계] 약물 상호작용 분석 (DUR API) 시작...")
    
    print(f"")
    dur_results=analyze_interaction(drug_list, item_codes)
    
    check_dur_api(item_codes, DRUG_API_KEY)
    print("\n🔍 [+] AI가 DUR 결과를 분석하여 위험도를 판단 중...")
    dur_ai_analysis=dur_ai(
    drug_list,
    "\n".join(drug_list),
    item_codes,
    OPENAI_API_KEY,
    OPENAI_MODEL
    )
    
    if dur_ai_analysis:
        print(f"\n{dur_ai_analysis}")

    print("\n" + "=" * 60)
    print("🎉 PillMate PRO 파이프라인 종료!")



# ==========================================
# 🚀 파이썬 실행 버튼
# ==========================================
if __name__ == "__main__":
    main()
