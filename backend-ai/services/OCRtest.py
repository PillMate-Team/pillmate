import requests
import uuid
import time
import json

# 1. 완벽하게 가져오신 URL 세팅 완료!
API_URL = "https://594h3g77j7.apigw.ntruss.com/custom/v1/51476/672f44131c4151b762e1a4d59ac058073274c863909008222e84adeb33649692/general"

# 2. 🚨 아까 캡처 화면에 있던 bWROWU... 로 시작하는 진짜 시크릿 키를 여기에 넣어주세요!
SECRET_KEY = "api key 넣어주세요"

# 3. 테스트할 약봉투 사진 파일 이름 (파이썬 파일이랑 같은 폴더에 sample.jpg가 있어야 합니다!)
IMAGE_PATH = "sample.jpg"

# 4. 네이버 서버가 요구하는 양식(JSON) 세팅
request_json = {
    'images': [
        {
            'format': 'jpg',
            'name': 'demo' # 임의의 이름
        }
    ],
    'requestId': str(uuid.uuid4()), # 랜덤한 요청 ID
    'version': 'V2',
    'timestamp': int(round(time.time() * 1000))
}

payload = {'message': json.dumps(request_json).encode('UTF-8')}
files = [('file', open(IMAGE_PATH, 'rb'))]
headers = {'X-OCR-SECRET': SECRET_KEY}

# 5. 서버로 사진 쏘기!
print("📸 네이버 클로바 OCR 서버로 약봉투 사진 전송 중...")
response = requests.post(API_URL, headers=headers, data=payload, files=files)

# 6. 결과 확인
if response.status_code == 200:
    print("🎉 OCR 인식 성공!\n")
    data = response.json()
    
    # 지저분한 데이터 다 떼어내고 '글씨(텍스트)'만 순서대로 합치기
    extracted_text = ""
    for field in data['images'][0]['fields']:
        extracted_text += field['inferText'] + " "
        
    print("====================================")
    print(f"📄 사진에서 뽑아낸 글씨: \n{extracted_text}")
    print("====================================")
else:
    print(f"😭 에러 발생: {response.status_code}")
    print(response.text)