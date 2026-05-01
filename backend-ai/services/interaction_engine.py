from services.check_interaction import fetch_dur_interactions
from config import DRUG_API_KEY,OPENAI_API_KEY,OPENAI_MODEL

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
