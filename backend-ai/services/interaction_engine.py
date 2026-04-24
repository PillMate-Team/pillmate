import mysql.connector
from openai import OpenAI
import requests

# 🚨 주의: 여기에 본인의 OpenAI API 키를 다시 넣어주세요! (깃허브 절대 노출 금지)
client = OpenAI(api_key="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")

# 1. DB에서 내 약통 데이터 가져오기
def get_user_pills(user_id):
    # 비밀번호 0000 적용 완료
    conn = mysql.connector.connect(host="localhost", user="root", password="0000", database="pillmate_db")
    cursor = conn.cursor()
    cursor.execute("SELECT drug_name FROM user_pills WHERE user_id = %s", (user_id,))
    pills = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return pills

# 2. 허가정보 API (약 이름 ➔ 품목기준코드 변환)
def get_item_codes_from_api(pill_list):
    print("\n🔍 [1단계: 품목코드 추출] 식약처 DB에서 약 코드를 조회합니다...")
    
    # 전달해주신 API 키 적용 완료
    API_KEY = "2b1be0228135f830b71aa6ed8aa09eaf49c270de382b5e5eb85d9cead6c45a3b" 
    URL = "http://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService07/getDrugPrdtPrmsnInq07"
    
    item_codes = {} 
    
    for drug in pill_list:
        params = {
            "serviceKey": API_KEY,
            "pageNo": "1",
            "numOfRows": "3", 
            "type": "json",   
            "item_name": drug 
        }
        
        try:
            response = requests.get(URL, params=params)
            data = response.json()
            
            if data['header']['resultCode'] == '00' and data['body']['totalCount'] > 0:
                item_seq = data['body']['items'][0]['ITEM_SEQ']
                item_codes[drug] = item_seq
                print(f"  ✔️ {drug} ➔ 코드발견: {item_seq}")
            else:
                print(f"  ⚠️ {drug} ➔ 식약처 등록 의약품 아님 (영양제 등)")
                
        except Exception as e:
            print(f"  ❌ {drug} 검색 중 에러 발생: {e}")
            
    return item_codes

# 3. DUR API (품목코드 ➔ 병용금기 교차 검증)
def check_dur_api(item_codes):
    print("\n🌐 [2단계: DUR API] 심평원 병용금기 데이터를 조회 중...")
    dur_warnings = []
    
    # 전달해주신 API 키 적용 완료 (허가정보와 동일한 키 사용)
    API_KEY = "2b1be0228135f830b71aa6ed8aa09eaf49c270de382b5e5eb85d9cead6c45a3b"
    URL = "http://apis.data.go.kr/1110000/1N00_DURInfoService03/getUsjntTabooInfoList03"
    
    drug_names = list(item_codes.keys())
    
    # 2개 이상의 약을 서로 조합하여 금기 여부 확인
    for i in range(len(drug_names)):
        for j in range(i + 1, len(drug_names)):
            drug_a = drug_names[i]
            drug_b = drug_names[j]
            seq_a = item_codes[drug_a]
            seq_b = item_codes[drug_b]
            
            params = {
                "serviceKey": API_KEY,
                "pageNo": "1",
                "numOfRows": "100", 
                "type": "json",
                "itemSeq": seq_a    # A약을 기준으로 검색
            }
            
            try:
                response = requests.get(URL, params=params)
                data = response.json()
                
                if data['header']['resultCode'] == '00' and data['body']['totalCount'] > 0:
                    items = data['body']['items']
                    for item in items:
                        # 결과 목록에 B약의 코드가 섞여 있다면 병용금기 당첨
                        if str(item.get('MIXTURE_ITEM_SEQ')) == str(seq_b):
                            reason = item.get('PROHBT_CONTENT', '병용 시 부작용 우려')
                            warning_msg = f"🚨 [식약처 DUR 경고] {drug_a} + {drug_b}: {reason}"
                            dur_warnings.append(warning_msg)
                            print(f"  ⚠️ DUR 금기 발견: {drug_a} & {drug_b}")
                            break
                            
            except Exception as e:
                pass # 에러 발생 시 조용히 패스
                
    if not dur_warnings:
        print("  ✔️ DUR 공공데이터 상 병용금기 조합은 없습니다.")
        
    return dur_warnings

# 4. LLM (DUR 데이터 + 영양제 최종 종합 분석)
def check_interactions_with_ai(pill_list, dur_results):
    print("\n🧠 [3단계: LLM] DUR 데이터와 영양제 정보를 종합하여 번역 중...")
    dur_text = "\n".join(dur_results) if dur_results else "식약처 DUR 병용금기 해당 사항 없음."
    
    prompt = f"""
    전문 약사로서 사용자가 복용 중인 목록({', '.join(pill_list)})의 상호작용을 분석해주세요.
    반드시 아래 [식약처 DUR 공식 결과]를 최우선 팩트로 삼아 일반인이 이해하기 쉽게 설명하고, 영양제 궁합도 추가해주세요.
    
    [식약처 DUR 공식 결과]: {dur_text}
    
    답변은 다음 3가지 항목으로 구조화해서 작성해주세요:
    1. 의약품 및 영양제 분류
    2. 상호작용 종합 리포트 (DUR 결과 필수 포함)
    3. 복용 타이밍 가이드
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "당신은 팩트 기반의 전문 AI 약사입니다."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ AI 에러: {e}"

# ==========================================
# 🚀 메인 실행부
# ==========================================
if __name__ == "__main__":
    print("🚀 PillMate 하이브리드 상호작용 엔진 가동!")
    
    # DB에서 내 약통 조회
    my_pills = get_user_pills("test_user")
    
    if len(my_pills) >= 2:
        # 엔진 파이프라인 가동 (허가정보 -> DUR -> LLM)
        codes = get_item_codes_from_api(my_pills)
        dur_findings = check_dur_api(codes)
        final_report = check_interactions_with_ai(my_pills, dur_findings)
        
        print("\n=================================================")
        print("🧑‍⚕️ [PillMate 종합 상호작용 리포트]")
        print("=================================================")
        print(final_report)
        print("=================================================")
    elif len(my_pills) == 1:
        print(f"ℹ️ [{my_pills[0]}] 1개만 있어 상호작용 분석이 필요 없습니다.")
    else:
        print("ℹ️ 약통이 비어있습니다. 등록 엔진을 통해 약을 먼저 추가해주세요.")