import requests
from urllib.parse import unquote

# 1. 인증키 설정 (unquote 사용)
API_KEY = unquote("API 키를 넣어라")

# 2. URL 수정 (DURPrdlstInfoService03 내의 getDurPrdlstInfoList03 사용)
# 서비스명과 기능명의 숫자가 일치해야 404가 안 납니다.
url = "http://apis.data.go.kr/1471000/DURPrdlstInfoService03/getDurPrdlstInfoList03"

params = {
    "serviceKey": API_KEY,
    "itemName": "아스피린", 
    "type": "json",
    "numOfRows": 5
}

print(f"📡 DUR 서버({url})에 접속 시도 중...")

try:
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        items = data.get('body', {}).get('items', [])
        
        if items:
            print("🎉 데이터를 성공적으로 가져왔습니다!\n")
            for item in items:
                print(f"💊 제품명: {item.get('ITEM_NAME')}")
                print(f"🆔 품목기준코드: {item.get('ITEM_SEQ')}") # 이 번호를 찾으시는 거죠!
                print(f"🏢 제약사: {item.get('ENTP_NAME')}")
                print("-" * 30)
        else:
            print("❌ 검색 결과가 없습니다. 파라미터(itemName 등)를 확인하세요.")
            # 데이터가 없을 때 서버 응답 구조 확인용
            print(f"서버 응답: {data}")
            
    elif response.status_code == 404:
        print("❌ 404 에러: 주소가 틀렸습니다. 서비스의 정확한 오퍼레이션 명칭을 확인해야 합니다.")
    else:
        print(f"❌ 호출 실패 (상태 코드: {response.status_code})")
        print(f"응답 내용: {response.text}")

except Exception as e:
    print