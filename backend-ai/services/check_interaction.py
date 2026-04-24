import requests
import time


DUR_URL = "https://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03"


def fetch_dur_interactions(item_seq: str, api_key: str, max_retries: int = 3, retry_delay: float = 1.5) -> list[dict]:
    params = {
        "serviceKey": api_key,
        "pageNo": "1",
        "numOfRows": "100",
        "type": "json",
        "itemSeq": item_seq,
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


def check_dur_api(item_codes: dict[str, str], api_key: str) -> list[str]:
    print("\n🌐 [2단계: DUR API] 심평원 병용금기 데이터를 조회 중...")
    dur_warnings: list[str] = []
    dur_lookup_cache: dict[str, list[dict]] = {}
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


if __name__ == "__main__":
    from config import DRUG_API_KEY

    sample_item_seq = "200108429"
    items = fetch_dur_interactions(sample_item_seq, DRUG_API_KEY)

    if items:
        print("🎉 병용금기 리스트를 찾았습니다.\n")
        for item in items[:10]:
            print(f"⚠️ 금기약물: {item.get('MIXTURE_ITEM_NAME')}")
            print(f"ℹ️ 사유: {item.get('PROHBT_CONTENT')}")
            print("-" * 30)
    else:
        print("✅ 특별한 병용금기 사항이 없습니다.")
