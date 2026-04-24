import requests
import json

API_KEY = "api key 넣어주세요"

url = "http://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"

params = {
    "serviceKey": API_KEY,
    "itemName": "타이레놀",       
    "type": "json"          
}

print("📡 식약처 서버에 데이터 요청 중...")
response = requests.get(url, params=params)

if response.status_code == 200:
    print("🎉 데이터 호출 성공!\n")
    data = response.json()
    print(json.dumps(data, indent=4, ensure_ascii=False))
else:
    print(f"😭 에러 났어요... 에러 코드: {response.status_code}")