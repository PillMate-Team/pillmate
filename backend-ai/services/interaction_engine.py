import sys
from pathlib import Path

import pymysql
from openai import OpenAI

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, DRUG_API_KEY, OPENAI_API_KEY
from services.check_interaction import check_dur_api
from services.get_item_seq import get_item_codes_from_api


client = OpenAI(api_key=OPENAI_API_KEY)


def _configure_console_output() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# 1. DB에서 내 약통 데이터 가져오기
def get_user_pills(user_id):
    conn = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        port=DB_PORT,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT m.drug_name
                FROM pill_boxes pb
                JOIN medications m ON pb.item_seq = m.item_seq
                WHERE pb.user_id = %s
                ORDER BY pb.id ASC
                """,
                (user_id,),
            )
            pills = [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()
    return pills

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


if __name__ == "__main__":
    _configure_console_output()
    print("🚀 PillMate 하이브리드 상호작용 엔진 가동!")
    
    my_pills = get_user_pills("test_user")
    
    if len(my_pills) >= 2:
        codes = get_item_codes_from_api(my_pills, DRUG_API_KEY)
        dur_findings = check_dur_api(codes, DRUG_API_KEY)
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
