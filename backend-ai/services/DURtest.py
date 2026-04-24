import requests
import json

# 1. 알려주신 API 인증키 (변수 꼬임 방지를 위해 여기에 딱 박아둡니다!)
API_KEY = "api key 넣어주세요"

# 2. 심평원 DUR 병용금기 API 주소
url = "http://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03"

# 3. 디아제팜 딱 하나만 세팅!
params = {
    "serviceKey": API_KEY,
    "type": "json",
    "numOfRows": 5  # "딱 5개만 줘봐!"
}

# 4. 서버에 요청 보내기
print("🚨 심평원 DUR 서버에 병용금기 데이터 요청 중...")
response = requests.get(url, params=params)

# 5. 결과 확인
if response.status_code == 200:
    print("🎉 DUR 데이터 호출 성공!\n")
    data = response.json()
    
    # items 배열 안에 있는 약 데이터들을 하나씩 꺼내서 반복!
    items = data['body']['items']
    for item in items:
        drug_a = item['ITEM_NAME']
        drug_b = item['MIXTURE_ITEM_NAME']
        warning = item['PROHBT_CONTENT']
        
        print(f"🚨 삐빅! [{drug_a}] 와 [{drug_b}]는 같이 먹으면 안 됩니다! (사유: {warning})")