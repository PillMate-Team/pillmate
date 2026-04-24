import requests


ITEM_SEQ_URL = "http://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/getDrugPrdtPrmsnInq07"


def get_item_seq_for_drug(drug_name: str, api_key: str) -> str | None:
    params = {
        "serviceKey": api_key,
        "pageNo": "1",
        "numOfRows": "3",
        "type": "json",
        "item_name": drug_name,
    }

    response = requests.get(ITEM_SEQ_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("header", {}).get("resultCode") != "00" or data.get("body", {}).get("totalCount", 0) == 0:
        return None

    items = data.get("body", {}).get("items", [])
    if not items:
        return None
    return items[0].get("ITEM_SEQ")


def get_item_codes_from_api(pill_list: list[str], api_key: str) -> dict[str, str]:
    print("\n🔍 [1단계: 품목코드 추출] 식약처 DB에서 약 코드를 조회합니다...")
    item_codes: dict[str, str] = {}

    for drug_name in pill_list:
        try:
            item_seq = get_item_seq_for_drug(drug_name, api_key)
            if item_seq:
                item_codes[drug_name] = item_seq
                print(f"  ✔️ {drug_name} -> 코드발견: {item_seq}")
            else:
                print(f"  ⚠️ {drug_name} -> 품목코드를 찾지 못했습니다.")
        except Exception as exc:
            print(f"  ❌ {drug_name} 검색 중 에러 발생: {exc}")

    return item_codes


if __name__ == "__main__":
    from config import DRUG_API_KEY

    sample_drug = "아스피린"
    item_seq = get_item_seq_for_drug(sample_drug, DRUG_API_KEY)

    if item_seq:
        print(f"💊 제품명: {sample_drug}")
        print(f"🆔 품목기준코드: {item_seq}")
    else:
        print("❌ 품목코드를 찾지 못했습니다.")
