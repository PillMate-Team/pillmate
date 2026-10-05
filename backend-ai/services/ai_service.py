import json

import requests


def call_chatgpt(prompt: str, api_key: str, model: str = "gpt-4o-mini", temperature: float = 0.2) -> str | None:
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
        },
        timeout=60,
    )

    if response.status_code != 200:
        print(f"❌ ChatGPT 에러 발생: {response.text}")
        return None

    return response.json()["choices"][0]["message"]["content"]


def extract_drug_names(extracted_text: str, api_key: str, model: str) -> list[str]:
    prompt = f"""
    처방전 텍스트에서 불필요한 정보(날짜, 병원 등) 및 용량(5mg 등)은 빼고 오직 순수 '약 이름'만 추출해서 파이썬 리스트(배열)로 주세요.
    예시: ["타이레놀정", "아목시실린캡슐"]
    절대 다른 설명은 붙이지 마세요.
    또한 처방전에 약과 성분이 같이 적혀있다면, 약 이름만 골라서 알려주세요.

    텍스트: {extracted_text}
    """
    response_text = call_chatgpt(prompt, api_key=api_key, model=model)
    if not response_text:
        return []

    clean_text = response_text.replace("```json", "").replace("```python", "").replace("```", "").strip()
    return json.loads(clean_text)


def summarize_medication(drug_name: str, efficacy: str, warning: str, api_key: str, model: str) -> str | None:
    if efficacy != "정보 없음":
        prompt = f"""
        당신은 친절한 약사입니다. 아래는 식약처의 전문 의약품 정보입니다.
        일반인이 이해하기 쉽도록, 전문 용어를 풀어서 핵심만 아주 짧게 요약해주세요.

        [약 이름]: {drug_name}
        [효능 효과]: {efficacy[:500]}
        [주의 사항]: {warning[:500]}

        아래 양식에 맞춰서 대답해주세요:
        ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
        ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
        """
    else:
        prompt = f"""
        당신은 전문 약사입니다. 식약처 DB에 아래 약의 정보가 없거나 부족합니다.
        일반인이 이해하기 쉽도록 이 약이 어떤 약인지 3줄로 요약해 주세요.

        [약 이름]: {drug_name}

        ✅ 어떤 약인가요?: (1~2문장으로 쉽게)
        ⚠️ 주의할 점은요?: (가장 중요한 부작용이나 금기사항 1~2문장)
        """

    return call_chatgpt(prompt, api_key=api_key, model=model)

_DUR_AI_RISK_CRITERIA = """
        위험도 판단 기준:
        - 위험: 함께 복용하면 생명에 지장을 줄 수 있음
        - 주의: 함께 복용하면 부작용이 우려됨
        - 안전: 함께 복용해도 큰 문제가 없음
"""

# 첫 줄의 RISK 태그는 interaction_service.parse_risk_level이 읽어서 risk_level로 변환하고,
# 사용자에게 보여주는 리포트에서는 제거한다.
_DUR_AI_OUTPUT_FORMAT = """
        반드시 아래 형식으로만 답해주세요.
        1번째 줄: RISK: 다음 셋 중 정확히 하나의 단어 (위험, 주의, 안전)
        2번째 줄부터: 이유를 2~4문장으로 설명 (의학적 근거 포함)
        위험도 기준 문장이나 이 형식 안내 문장은 답변에 다시 쓰지 마세요.
"""


def dur_ai(drug_names, dur_text, item_codes, api_key, model):
    if dur_text.strip():
        prompt = f"""
        당신은 복약 상담을 돕는 전문 AI 약사입니다.
        사용자가 복용 중인 약 목록은 다음과 같습니다: {", ".join(drug_names)}

        아래의 식약처 DUR 결과를 최우선 근거로 사용해 약 조합의 위험도를 판단해주세요.
        {_DUR_AI_RISK_CRITERIA}
        [식약처 DUR 결과]
        {dur_text}
        {_DUR_AI_OUTPUT_FORMAT}
        """
    else:
        prompt = f"""
        당신은 복약 상담을 돕는 전문 AI 약사입니다.
        사용자가 복용 중인 약 목록은 다음과 같습니다: {", ".join(drug_names)}

        식약처 DUR 결과가 없습니다.
        일반적인 약물 상호작용 관점에서 약 조합의 위험도를 추정해주세요.
        {_DUR_AI_RISK_CRITERIA}
        {_DUR_AI_OUTPUT_FORMAT}
        """

    return call_chatgpt(prompt, api_key=api_key, model=model)