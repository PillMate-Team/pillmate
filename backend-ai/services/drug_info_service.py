import requests
from config import DRUG_API_KEY

DRUG_SEARCH_URL = (
    "https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/"
    "getDrugPrdtPrmsnInq07"
)

DRUG_DETAIL_URL = (
    "https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/"
    "getDrugPrdtPrmsnDtlInq06"
)


def _clean_text(value: str | None) -> str:
    if not value:
        return "정보 없음"

    return (
        value.replace("<p>", "")
        .replace("</p>", "")
        .replace("&nbsp;", " ")
        .replace("\n", " ")
        .strip()
    )


def search_medications_from_api(
    query: str,
    api_key: str = DRUG_API_KEY,
    limit: int = 10,
) -> list[dict]:

    params = {
        "serviceKey": api_key,
        "pageNo": "1",
        "numOfRows": str(limit),
        "type": "json",
        "item_name": query.strip(),
    }

    response = requests.get(
        DRUG_SEARCH_URL,
        params=params,
        timeout=20,
    )

    response.raise_for_status()

    data = response.json()

    print("==== 식약처 검색 응답 ====")
    print(data)

    body = data.get("body", {})
    items = body.get("items", [])

    if isinstance(items, dict):
        items = [items]

    results = []

    for item in items:
        results.append(
            {
                "ITEM_SEQ": item.get("ITEM_SEQ"),
                "ITEM_NAME": item.get("ITEM_NAME"),
                "ENTP_NAME": item.get("ENTP_NAME"),
                "BIG_PRDT_IMG_URL": item.get("BIG_PRDT_IMG_URL"),
                "SPCLTY_PBLC": item.get("SPCLTY_PBLC"),
                "PRDUCT_TYPE": item.get("PRDUCT_TYPE"),
                "efcy_qesitm": _clean_text(item.get("EE_DOC_DATA")),
                "use_method_qesitm": _clean_text(item.get("UD_DOC_DATA")),
                "atpn_qesitm": _clean_text(item.get("NB_DOC_DATA")),
            }
        )

    return results


def fetch_medication_detail(
    drug_name: str,
    api_key: str = DRUG_API_KEY,
) -> dict | None:

    params = {
        "serviceKey": api_key,
        "item_name": drug_name.strip(),
        "type": "json",
    }

    response = requests.get(
        DRUG_DETAIL_URL,
        params=params,
        timeout=30,
    )

    response.raise_for_status()

    data = response.json()

    body = data.get("body", {})
    items = body.get("items", [])

    if isinstance(items, dict):
        items = [items]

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

    return {
        "item_name": item.get("ITEM_NAME", "정보 없음"),
        "entp_name": item.get("ENTP_NAME", "정보 없음"),
        "chart": item.get("CHART", "정보 없음"),
        "etc_otc": item.get("ETC_OTC_CODE", "정보 없음"),
        "storage": item.get("STORAGE_METHOD", "정보 없음"),
        "item_seq": item.get("ITEM_SEQ"),
        "efficacy": _clean_text(item.get("EE_DOC_DATA")),
        "usage": _clean_text(item.get("UD_DOC_DATA")),
        "warning": _clean_text(item.get("NB_DOC_DATA")),
    }


def print_medication_detail(detail: dict) -> None:
    print("\n── 📋 약 정보 ─────────────────")

    print(f"약품명       : {detail['item_name']}")
    print(f"제조사       : {detail['entp_name']}")
    print(f"제형         : {detail['chart']}")
    print(f"구분         : {detail['etc_otc']}")
    print(f"보관방법     : {detail['storage']}")
    print(f"품목일련번호 : {detail['item_seq']}")

    print("\n[효능·효과]")
    print(detail["efficacy"][:300])

    print("\n[복용법]")
    print(detail["usage"][:300])

    print("\n[주의사항]")
    print(detail["warning"][:300])

    print("────────────────────────────")