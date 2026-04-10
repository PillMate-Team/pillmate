import requests
import json
import uuid
import time

# ==========================================
# 🔑 1. 각종 API 키 세팅
# ==========================================
CLOVA_URL = "https://594h3g77j7.apigw.ntruss.com/custom/v1/51476/672f44131c4151b762e1a4d59ac058073274c863909008222e84adeb33649692/general"
CLOVA_SECRET = "VFVObndnc0F0UlhncHJqd1JxWWNOYlRSZmpGWEtTUUg="
GEMINI_API_KEY = "AIzaSyBwyyZdxWeYoB9dq_wIL4DDYf8-s2FcEFM" 
DRUG_API_KEY = "2b1be0228135f830b71aa6ed8aa09eaf49c270de382b5e5eb85d9cead6c45a3b"

IMAGE_PATH = "sample.jpg" # 테스트할 약봉투 사진

# ==========================================
# 🚀 3단 콤보 로직 시작!
# ==========================================

def main():
    print("--------------------------------------------------")
    print("🔄 [1단계] 네이버 클로바 OCR이 사진을 읽고 있습니다...")
    
    ocr_request_json = {
        'images': [{'format': 'jpg', 'name': 'demo'}],
        'requestId': str(uuid.uuid4()),
        'version': 'V2',
        'timestamp': int(round(time.time() * 1000))
    }
    payload = {'message': json.dumps(ocr_request_json).encode('UTF-8')}
    
    try:
        files = [('file', open(IMAGE_PATH, 'rb'))]
    except FileNotFoundError:
        print(f"❌ '{IMAGE_PATH}' 파일을 찾을 수 없습니다. 폴더에 사진 파일이 있는지 확인해주세요!")
        return
        
    headers = {'X-OCR-SECRET': CLOVA_SECRET}
    
    ocr_response = requests.post(CLOVA_URL, headers=headers, data=payload, files=files)
    
    if ocr_response.status_code != 200:
        print("❌ OCR 실패:", ocr_response.text)
        return

    ocr_data = ocr_response.json()
    extracted_text = ""
    for field in ocr_data['images'][0]['fields']:
        extracted_text += field['inferText'] + " "
        
    print(f"✔️ OCR 추출 완료 (총 {len(extracted_text)}자)")


    print("\n--------------------------------------------------")
    print("🧠 [2단계] AI 거름망(Gemini) 세팅 중... (자동 탐색 기능 작동) 🔍")
    
    # 🎯 [핵심] 구글 서버에 "현재 내 키로 쓸 수 있는 모델 목록"을 직접 물어봅니다!
    models_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
    models_resp = requests.get(models_url)
    
    if models_resp.status_code != 200:
        print("❌ Gemini 모델 목록 조회 실패:", models_resp.text)
        return
        
    models_data = models_resp.json()
    
    # generateContent(텍스트 생성) 기능이 있는 모델만 싹 걸러내기
    valid_models = []
    for m in models_data.get('models', []):
        if 'generateContent' in m.get('supportedGenerationMethods', []):
            valid_models.append(m['name'])
            
    if not valid_models:
        print("❌ 현재 API 키로 사용할 수 있는 Gemini 모델이 아예 없습니다. 구글 AI Studio에서 새 키를 발급받으셔야 합니다.")
        return
        
    # 걸러진 목록 중 가장 안정적인 모델 알아서 선택 (flash -> pro -> 아무거나)
    target_model = valid_models[0]
    for m in valid_models:
        if 'gemini-1.5-flash' in m:
            target_model = m
            break
        elif 'gemini-1.0-pro' in m:
            target_model = m
            
    print(f"✔️ 내 계정에 딱 맞는 모델 자동 선택됨: [{target_model}]")
    print("🧠 AI가 쓰레기 데이터를 버리고 '약 이름'만 골라냅니다...")

    prompt = f"""
    다음 텍스트는 사용자가 찍은 약봉투/처방전 사진에서 추출한 글자들입니다.
    이 중에서 불필요한 정보(날짜, 병원 이름, 주소, 와이파이, 복용법 등)는 모두 버리고,
    오직 '약 이름'만 추출해서 파이썬 리스트(배열) 형태로 대답해주세요.
    예시: ["타이레놀정", "아목시실린캡슐"]
    절대 다른 설명은 붙이지 말고 리스트만 출력하세요.
    
    텍스트: {extracted_text}
    """
    
    # 자동 선택된 모델로 명령 전송!
    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/{target_model}:generateContent?key={GEMINI_API_KEY}"
    gemini_payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    gemini_response = requests.post(gemini_url, headers={"Content-Type": "application/json"}, json=gemini_payload)
    
    if gemini_response.status_code == 200:
        gemini_data = gemini_response.json()
        ai_text = gemini_data['candidates'][0]['content']['parts'][0]['text']
        
        try:
            clean_text = ai_text.replace('```json', '').replace('```python', '').replace('```', '').strip()
            drug_list = json.loads(clean_text)
            print(f"✔️ AI 추출 성공! 찾은 약 목록: {drug_list}")
        except Exception as e:
            print(f"❌ AI 답변 해석 실패: {ai_text}")
            return
    else:
        print(f"❌ Gemini 통신 에러: {gemini_response.text}")
        return


    print("\n--------------------------------------------------")
    print("📡 [3단계] 추출된 약 이름으로 식약처 DB를 털어옵니다...")
    
    drug_url = "http://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"
    
    # 만약 영수증을 넣어서 약 이름이 안 나왔다면 여기서 스톱!
    if not drug_list:
        print("  ❌ AI가 사진에서 약 이름을 찾지 못했습니다. (진짜 약봉투 사진이 맞는지 확인해주세요!)")
        return
        
    for drug_name in drug_list:
        print(f"\n🔍 검색 중: {drug_name}")
        params = {
            "serviceKey": DRUG_API_KEY,
            "itemName": drug_name,
            "type": "json"
        }
        
        drug_response = requests.get(drug_url, params=params)
        
        if drug_response.status_code == 200:
            drug_data = drug_response.json()
            if drug_data['body']['totalCount'] > 0:
                item = drug_data['body']['items'][0]
                print(f"  ✅ [효능] {item.get('efcyQesitm', '정보 없음').strip()[:50]}...") 
                print(f"  ⚠️ [주의] {item.get('atpnQesitm', '정보 없음').strip()[:50]}...")
            else:
                print("  ❌ 식약처 DB에 해당 약품 데이터가 없습니다.")
        else:
            print(f"  ❌ API 연결 에러: {drug_response.status_code}")

    print("\n🎉 모든 파이프라인(3단 로직)이 성공적으로 끝났습니다!")

if __name__ == "__main__":
    main()