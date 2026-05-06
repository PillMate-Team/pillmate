import requests
from config import DRUG_API_KEY

DRUG_SEARCH_URL = "http://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/getDrugPrdtPrmsnInq07"
DRUG_DETAIL_URL = "https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/getDrugPrdtPrmsnDtlInq06"


def _clean_text(value: str | None) -> str | None:
    if not value:
        return None
    return " ".join(value.replace("\n", " ").split())


def search_medications_from_api(query: str, api_key: str, limit: int = 10) -> list[dict]:
    params = {
        "serviceKey": api_key,
        "pageNo": "1",
        "numOfRows": str(limit),
        "type": "json",
        "item_name": query.strip(),
    }
    response = requests.get(DRUG_SEARCH_URL, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    if data.get("header", {}).get("resultCode") != "00":
        return []

    items = data.get("body", {}).get("items", []) or []
    results = []
    for item in items:
        results.append(
            {
                "item_seq": item.get("ITEM_SEQ"),
                "drug_name": item.get("ITEM_NAME"),
                "manufacturer": item.get("ENTP_NAME"),
                "efficacy": _clean_text(item.get("EE_DOC_DATA")),
                "warning": _clean_text(item.get("NB_DOC_DATA")),
            }
        )
    return [result for result in results if result["item_seq"] and result["drug_name"]]


def fetch_medication_detail(drug_name: str, DRUG_API_KEY: str) -> dict | None:
    params = {
        "serviceKey": DRUG_API_KEY,
        "item_name": drug_name.replace(" ", ""),
        "type": "json",
    }
    response = requests.get(DRUG_DETAIL_URL, params=params, timeout=30)
    if response.status_code != 200:
        print("    ❌ 식약처 API 서버 에러")
        return None

    items = response.json().get("body", {}).get("items", [])
    return items[0] if items else None


def parse_medication_detail(item: dict | None) -> dict:
    if not item:
        return {
            "item_name": "정보 없음",
            "entp_name": "정보 없음",
            "chart": "정보 없음",
            "etc_otc": "정보 없음",
            "storage": "정보 없음",
            "item_seq": None,
            "efficacy": "정보 없음",
            "usage": "정보 없음",
            "warning": "정보 없음",
        }

    raw_ee = item.get("EE_DOC_DATA")
    raw_ud = item.get("UD_DOC_DATA")
    raw_nb = item.get("NB_DOC_DATA")

    return {
        "item_name": item.get("ITEM_NAME", "정보 없음"),
        "entp_name": item.get("ENTP_NAME", "정보 없음"),
        "chart": item.get("CHART", "정보 없음"),
        "etc_otc": item.get("ETC_OTC_CODE", "정보 없음"),
        "storage": item.get("STORAGE_METHOD", "정보 없음"),
        "item_seq": item.get("ITEM_SEQ"),
        "efficacy": raw_ee.replace("\n", " ") if raw_ee else "정보 없음",
        "usage": raw_ud.replace("\n", " ") if raw_ud else "정보 없음",
        "warning": raw_nb.replace("\n", " ") if raw_nb else "정보 없음",
    }


def print_medication_detail(detail: dict) -> None:
    print("\n    ── 📋 식약처 원본 데이터 ──────────────")
    print(f"    약품명     : {detail['item_name']}")
    print(f"    제조사     : {detail['entp_name']}")
    print(f"    제형       : {detail['chart']}")
    print(f"    구분       : {detail['etc_otc']}")
    print(f"    보관방법   : {detail['storage']}")
    print(f"    품목일련번호: {detail['item_seq'] if detail['item_seq'] else '없음'}")
    print(f"    효능·효과  : {detail['efficacy'][:300]}{'...' if len(detail['efficacy']) > 300 else ''}")
    print(f"    주의사항   : {detail['warning'][:300]}{'...' if len(detail['warning']) > 300 else ''}")
    print("    ────────────────────────────────────────")
