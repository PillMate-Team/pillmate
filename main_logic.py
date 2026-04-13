import requests
import json
import uuid
import time

# ==========================================
# 🔑 환경 변수 및 API 키 세팅
# ==========================================
CLOVA_URL = "https://594h3g77j7.apigw.ntruss.com/custom/v1/51476/672f44131c4151b762e1a4d59ac058073274c863909008222e84adeb33649692/general"
CLOVA_SECRET = "VFVObndnc0F0UlhncHJqd1JxWWNOYlRSZmpGWEtTUUg="
DRUG_API_KEY = "2b1be0228135f830b71aa6ed8aa09eaf49c270de382b5e5eb85d9cead6c45a3b"

# 발급받으신 OpenAI 유료 키
OPENAI_API_KEY = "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"

IMAGE_PATH = "sample2.jpg"

# ==========================================
# 🛠️ ChatGPT 전용 호출 함수
# ==========================================
def call_chatgpt(prompt):
    """OpenAI API를 호출하는 깔끔한 전용 함수"""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {OPENAI_API_KEY}"
    }
    payload = {
        "model": "gpt-4o-mini", 
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2 
    }
    
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code == 200:
        return response.json()['choices'][0]['message']['content']
    else:
        print(f"❌ ChatGPT 에러 발생: {response.text}")
        return None

# ==========================================
# 🚀 PillMate 메인 파이프라인 (ChatGPT 유료 에디션)
# ==========================================
def main():
    print("=" * 60)
    print("💊 PillMate Core Engine (ChatGPT PRO 에디션)")
    print("=" * 60)
    
    # --------------------------------------------------
    # 🔄 [1단계] 네이버 클로바 OCR
    # --------------------------------------------------
    print("\n🔄 [1단계] 네이버 클로바 OCR이 사진을 읽고 있습니다...")
    ocr_request_json = {'images': [{'format': 'jpg', 'name': 'demo'}], 'requestId': str(uuid.uuid4()), 'version': 'V2', 'timestamp': int(round(time.time() * 1000))}
    
    try:
        files = [('file', open(IMAGE_PATH, 'rb'))]
    except FileNotFoundError:
        print(f"❌ '{IMAGE_PATH}' 파일을 찾을 수 없습니다.")
        return
        
    ocr_response = requests.post(CLOVA_URL, headers={'X-OCR-SECRET': CLOVA_SECRET}, data={'message': json.dumps(ocr_request_json).encode('UTF-8')}, files=files)
    
    if ocr_response.status_code != 200:
        print("❌ OCR 통신 실패")
        return

    ocr_data = ocr_response.json()
    extracted_text = "".join([field['inferText'] + " " for field in ocr_data['images'][0]['fields']])
    print(f"✔️ OCR 추출 완료 (총 {len(extracted_text)}자 확보)")

    # --------------------------------------------------
    # 🧠 [2단계] ChatGPT: 약 이름 추출
    # --------------------------------------------------
    print("\n🧠 [2단계] ChatGPT가 약 이름을 골라내고 있습니다...")
    prompt_extract = f"""
    처방전 텍스트에서 불필요한 정보(날짜, 병원 등) 및 용량(5mg 등)은 빼고 오직 순수 '약 이름'만 추출해서 파이썬 리스트(배열)로 주세요.
    예시: ["타이레놀정", "아목시실린캡슐"]
    절대 다른 설명은 붙이지 마세요.
    
    텍스트: {extracted_text}
    """
    
    ai_text = call_chatgpt(prompt_extract)
    
    if not ai_text:
        print("❌ 약 이름 추출 실패. 프로그램을 종료합니다.")
        return
        
    # JSON 파싱
    clean_text = ai_text.replace('```json', '').replace('```python', '').replace('```', '').strip()
    drug_list = json.loads(clean_text)
    print(f"✔️ ChatGPT 추출 성공! 목록: {drug_list}")

    # --------------------------------------------------
    # 📡 [3 & 4단계] 식약처 데이터 조회 및 ChatGPT 요약
    # --------------------------------------------------
    print("\n📡 [3단계] 식약처 데이터 조회 및 요약 진행...")
    drug_url = 'https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/getDrugPrdtPrmsnInq07'
    
    for drug_name in drug_list:
        print(f"\n=========================================")
        print(f"🔍 타겟: [ {drug_name} ]")
        
        # 공백 제거로 검색 확률 높이기
        search_name = drug_name.replace(" ", "")
        params = {"serviceKey": DRUG_API_KEY, "item_name": search_name, "type": "json"}
        drug_response = requests.get(drug_url, params=params)
        
        if drug_response.status_code == 200:
            try:
                items = drug_response.json().get('body', {}).get('items', [])
                if items and len(items) > 0:
                    item = items[0]
                    raw_ee = item.get('EE_DOC_DATA')
                    raw_nb = item.get('NB_DOC_DATA')
                    ee_data = raw_ee.replace('\n', ' ') if raw_ee else '정보 없음'
                    nb_data = raw_nb.replace('\n', ' ') if raw_nb else '정보 없음'
                    
                    if ee_data != '정보 없음':
                        print(f"    ✨ 식약처 전문 데이터를 ChatGPT가 일반인 맞춤 요약 중...")
                        prompt_summary = f"""
                        당신은 친절한 약사입니다. 아래는 식약처의 전문 의약품 정보입니다.
                        일반인이 이해하기 쉽도록, 전문 용어를 풀어서 핵심만 아주 짧게 요약해주세요.
                        
                        [약 이름]: {drug_name}
                        [효능 효과]: {ee_data[:500]} 
                        [주의 사항]: {nb_data[:500]}
                        
                        아래 양식에 맞춰서 대답해주세요:
                        ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
                        ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
                        """
                        print(f"\n{call_chatgpt(prompt_summary)}")
                    else:
                        print(f"    ⚠️ [식약처 원본 효능 데이터가 비어있음]")
                        print(f"    👉 주성분: {item.get('MAIN_ITEM_INGR', '정보 없음')}")
                        print(f"    🚑 식약처 데이터가 부족하여 AI 약사에게 직접 물어봅니다...")
                        
                        prompt_backup = f"""
                        당신은 전문 약사입니다. 식약처 DB에 아래 약의 정보가 부족합니다.
                        일반인이 이해하기 쉽도록 이 약이 어떤 약인지 3줄로 요약해 주세요.
                        
                        [약 이름]: {drug_name}
                        
                        ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
                        ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
                        """
                        print(f"\n{call_chatgpt(prompt_backup)}")

                else:
                    print(f"    ❌ 식약처 DB에 '{drug_name}' 등록 정보가 없습니다.")
                    print(f"    🚑 식약처에 아예 등록되지 않아 AI 약사에게 직접 물어봅니다...")
                    
                    prompt_backup = f"""
                    당신은 전문 약사입니다. 식약처 DB에 아래 약의 정보가 없거나 부족합니다.
                    당신의 지식을 바탕으로 일반인이 이해하기 쉽도록 이 약이 어떤 약인지 3줄로 요약해 주세요.
                    
                    [약 이름]: {drug_name}
                    
                    ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
                    ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
                    """
                    print(f"\n{call_chatgpt(prompt_backup)}")
            except Exception as e:
                print(f"    ❌ 데이터 파싱 에러: {e}")
        else:
            print(f"    ❌ 식약처 API 서버 에러")

    print("\n" + "=" * 60)
    print("🎉 PillMate PRO 파이프라인 종료!")

# ==========================================
# 🚀 파이썬 실행 버튼 (이 줄이 없으면 코드가 돌지 않습니다!)
# ==========================================
if __name__ == "__main__":
    main()