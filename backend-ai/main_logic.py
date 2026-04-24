import requests
import json
import uuid
import time
import pymysql  # DB 연동을 위해 추가된 라이브러리

# ==========================================
# 🔑 환경 변수 및 API 키 세팅
# ==========================================
CLOVA_URL = "https://594h3g77j7.apigw.ntruss.com/custom/v1/51476/672f44131c4151b762e1a4d59ac058073274c863909008222e84adeb33649692/general"
CLOVA_SECRET = "VFVObndnc0F0UlhncHJqd1JxWWNOYlRSZmpGWEtTUUg="    
DRUG_API_KEY = "2b1be0228135f830b71aa6ed8aa09eaf49c270de382b5e5eb85d9cead6c45a3b"    
OPENAI_API_KEY = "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"   
IMAGE_PATH = "sample2.jpg"

# ==========================================
# 💾 데이터베이스 저장 함수
# ==========================================
def save_pill_to_db(user_id, item_seq, drug_name, summary_text):
    """정규화된 클라우드 DB(medications, pill_boxes)에 데이터를 분배하여 저장하는 함수"""
    
    # 만약 식약처에서 번호를 못 받아왔다면, 임시 번호(이름)라도 넣어서 에러 방지
    if not item_seq:
        item_seq = f"UNKNOWN_{drug_name}" 

    try:
        db = pymysql.connect(
            host='pillmate-db.cpsymkuu20q8.eu-north-1.rds.amazonaws.com', 
            user='ansekals1',                                            
            password='eOONPtZjxK1mpHRNBLWs', 
            db='pillmate_db',                                            
            charset='utf8mb4',
            port=3306
        )
        
        with db.cursor() as cursor:
            # 1. ChatGPT 결과 파싱
            parts = summary_text.split('⚠️ 주의할 점은요?:')
            efficacy = parts[0].replace('✅ 어떤 약인가요?:', '').strip()
            warning = parts[1].strip() if len(parts) > 1 else ""

            # ==========================================
            # 🚀 [핵심 1] 약품 사전(medications)에 약 정보 넣기
            # INSERT IGNORE: 이미 사전에 있는 약이면 에러 없이 부드럽게 패스!
            # ==========================================
            sql_medication = """
            INSERT IGNORE INTO medications (item_seq, drug_name, efficacy, warning)
            VALUES (%s, %s, %s, %s)
            """
            cursor.execute(sql_medication, (item_seq, drug_name, efficacy, warning))

            # ==========================================
            # 🚀 [핵심 2] 내 약통(pill_boxes) 중복 검사 및 연결하기
            # ==========================================
            # ① 먼저 이 유저가 이 약을 이미 가지고 있는지 조회합니다.
            check_sql = "SELECT id FROM pill_boxes WHERE user_id = %s AND item_seq = %s"
            cursor.execute(check_sql, (user_id, item_seq))
            existing_pill = cursor.fetchone()

            # ② 검색 결과가 없을 때(새로운 약일 때)만 약통에 넣습니다!
            if not existing_pill:
                sql_pill_box = """
                INSERT INTO pill_boxes (user_id, item_seq)
                VALUES (%s, %s)
                """
                cursor.execute(sql_pill_box, (user_id, item_seq))
                print(f"    ✨ [신규 등록 완료] '{drug_name}' (주민번호: {item_seq}) 약통에 쏙 넣었습니다!")
            else:
                # ③ 이미 있으면 넣지 않고 안내 메시지만 띄웁니다.
                print(f"    🔄 [중복 통과] '{drug_name}'(은)는 이미 내 약통에 존재합니다. (저장 생략)")
            
        db.commit()
        
    except pymysql.err.IntegrityError as e:
        print(f"    ⚠️ [DB 참조 에러] user_id가 users 테이블에 없거나 데이터가 꼬였습니다: {e}")
        if 'db' in locals() and db.open:
            db.rollback()
    except Exception as e:
        print(f"    ❌ [클라우드 DB 저장 에러] {e}")
        if 'db' in locals() and db.open:
            db.rollback()
    finally:
        if 'db' in locals() and db.open:
            db.close()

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
# 🚀 PillMate 메인 파이프라인
# ==========================================
def main():
    print("=" * 60)
    print("💊 PillMate Core Engine (ChatGPT + DB 연동 에디션)")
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
    # 📡 [3 & 4단계] 식약처 데이터 조회, AI 요약 및 DB 저장
    # --------------------------------------------------
    print("\n📡 [3단계] 약물 정보 분석 및 DB 저장 시작...")
    drug_url = 'https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/getDrugPrdtPrmsnDtlInq06'
    
    for drug_name in drug_list:
        print(f"\n=========================================")
        print(f"🔍 타겟: [ {drug_name} ]")
        
        # 공백 제거로 검색 확률 높이기
        search_name = drug_name.replace(" ", "")
        params = {"serviceKey": DRUG_API_KEY, "item_name": search_name, "type": "json"}
        drug_response = requests.get(drug_url, params=params)
        
        final_summary = "" # 최종 요약본을 담을 빈 그릇
        
        if drug_response.status_code == 200:
            try:
                items = drug_response.json().get('body', {}).get('items', [])
                if items and len(items) > 0:
                    item = items[0]
                    # ① 기본 정보
                    item_name = item.get('ITEM_NAME', '정보 없음')
                    entp_name = item.get('ENTP_NAME', '정보 없음')
                    chart = item.get('CHART', '정보 없음')
                    etc_otc = item.get('ETC_OTC_CODE', '정보 없음')

                    # ② 효능
                    raw_ee = item.get('EE_DOC_DATA')
                    ee_data = raw_ee.replace('\n', ' ') if raw_ee else '정보 없음'

                    # ③ 용법
                    raw_ud = item.get('UD_DOC_DATA')
                    ud_data = raw_ud.replace('\n', ' ') if raw_ud else '정보 없음'

                    # ④ 주의사항
                    raw_nb = item.get('NB_DOC_DATA')
                    nb_data = raw_nb.replace('\n', ' ') if raw_nb else '정보 없음'

                    # ⑤ 보관방법
                    storage = item.get('STORAGE_METHOD', '정보 없음')      
                    
                    # ⑥ 품목 고유 번호 (DUR 연동 시 필요)
                    item_seq = item.get('ITEM_SEQ', None) 
                    
                    # 결과값 출력
                    print(f"\n    ── 📋 식약처 원본 데이터 ──────────────")
                    print(f"    약품명     : {item_name}")
                    print(f"    제조사     : {entp_name}")
                    print(f"    제형       : {chart}")
                    print(f"    구분       : {etc_otc}")
                    print(f"    보관방법   : {storage}")
                    print(f"    품목일련번호: {item_seq if item_seq else '없음'}")
                    print(f"    효능·효과  : {ee_data[:300]}{'...' if len(ee_data) > 300 else ''}")
                    print(f"    주의사항   : {nb_data[:300]}{'...' if len(nb_data) > 300 else ''}")
                    print(f"    ────────────────────────────────────────")


                    # 만약 정보 없으면             
                    if ee_data != '정보 없음':
                        print(f"    ✨ 식약처 데이터를 ChatGPT가 요약 중...")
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
                        final_summary = call_chatgpt(prompt_summary)
                    else:
                        print(f"    ⚠️ [식약처 원본 효능 비어있음] AI 약사 등판...")
                        prompt_backup = f"""
                        당신은 전문 약사입니다. 식약처 DB에 아래 약의 정보가 부족합니다.
                        일반인이 이해하기 쉽도록 이 약이 어떤 약인지 3줄로 요약해 주세요.
                        
                        [약 이름]: {drug_name}
                        
                        ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
                        ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
                        """
                        final_summary = call_chatgpt(prompt_backup)

                else:
                    print(f"    ❌ 식약처 DB에 정보 없음. AI 약사 등판...")
                    prompt_backup = f"""
                    당신은 전문 약사입니다. 식약처 DB에 아래 약의 정보가 없거나 부족합니다.
                    당신의 지식을 바탕으로 일반인이 이해하기 쉽도록 이 약이 어떤 약인지 3줄로 요약해 주세요.
                    
                    [약 이름]: {drug_name}
                    
                    ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
                    ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
                    """
                    final_summary = call_chatgpt(prompt_backup)
            except Exception as e:
                print(f"    ❌ 데이터 파싱 에러: {e}")
        else:
            print(f"    ❌ 식약처 API 서버 에러")

        # ==========================================
        # 💾 [핵심!] 결과가 나왔다면 출력하고 DB에 저장!
        # ==========================================
        # (바꿀 코드)
        if final_summary:
            print(f"\n{final_summary}")
            
            # 테스트용 가짜 유저 아이디 (나중에 진짜 로그인 기능 붙이면 바꿀 예정)
            current_user = "test_user" 
            
            # 아까 식약처 API 응답에서 뽑아둔 item_seq를 같이 넘겨줍니다!
            save_pill_to_db(current_user, item_seq, drug_name, final_summary)

    print("\n" + "=" * 60)
    print("🎉 PillMate PRO 파이프라인 종료!")

# ==========================================
# 🚀 파이썬 실행 버튼
# ==========================================
if __name__ == "__main__":
    main()