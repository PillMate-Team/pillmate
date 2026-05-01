import requests
import time
 
# ✅ 본인 API 키 직접 입력
from config import DRUG_API_KEY
 
DUR_URL = "https://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03"
api_key= DRUG_API_KEY  
 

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
