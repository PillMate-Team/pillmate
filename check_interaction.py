import requests
from urllib.parse import unquote

# 1. 인증키 설정
API_KEY = unquote("api키를 넣어라")

url = "http://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03"

# 2. 파라미터 변수명을 가이드에 맞춰 수정 (service_key -> serviceKey)
params = {
    "serviceKey": API_KEY,  # 언더바(_) 없이 대문자 K 사용
    "itemSeq": "200108429", # 품목코드도 itemSeq로 수정 제안 (보통 대문자 S 사용)
    "type": "json",
    "numOfRows": 10
}

print(f"🚨 수정된 파라미터로 다시 조회 중...")

try:
    response = requests.get(url, params=params)
    
    if response.status_code == 200:
        data = response.json()
        items = data.get('body', {}).get('items', [])
        
        if items:
            print(f"🎉 성공! 병용금기 리스트를 찾았습니다.\n")
            for item in items:
                print(f"⚠️ 금기약물: {item.get('MIXTURE_ITEM_NAME')}")
                print(f"ℹ️ 사유: {item.get('PROHBT_CONTENT')}")
                print("-" * 30)
        else:
            print("✅ 특별한 병용금기 사항이 없습니다.")
    else:
        print(f"❌ 호출 실패 (상태 코드: {response.status_code})")
        print(f"응답 내용: {response.text}") # 401일 때 서버가 주는 메시지 확인

except Exception as e:
    print(f"🚨 에러: {e}")