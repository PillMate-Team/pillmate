import json

import requests


def call_chatgpt(prompt: str, api_key: str, model: str = "gpt-4o", temperature: float = 0.2) -> str | None:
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


def recommend_drug(report_data: dict, api_key: str, model: str) -> str:

    user_profile = report_data.get("user_profile", {})
    medications = report_data.get("current_medications", [])

    name = user_profile.get("name")
    birth_year = user_profile.get("birth_year")
    gender = "남성" if user_profile.get("gender") == "M" else "여성"
    allergies = ", ".join(user_profile.get("allergies", [])) or "없음"
    chronic_diseases = ", ".join(user_profile.get("chronic_diseases", [])) or "없음"
    current_conditions = ", ".join(user_profile.get("current_conditions", [])) or "없음"

    med_list = "\n".join(
        f"    약 이름: {m.get('name')} / 복용량: {m.get('dosage')} / 복용 주기: {m.get('frequency')} / 효능: {m.get('purpose')}"
        for m in medications
    ) or "    없음"

    prompt = f"""
    당신은 전문 AI 약사입니다. 사용자가 겪고 있는 증상에 가장 적합한 일반의약품을 추천해주세요.

    [사용자 기본 정보]
    이름:{name}
    출생연도:{birth_year}
    성별:{gender}
    
    [사용자의 건강 상태 정보]
    알러지:{allergies}
    기저질환:{chronic_diseases} 
    현재 앓고 있는 질병/증상:{current_conditions}
    
    [사용자가 현재 복용 중인 약 목록]
    {med_list}

    [복약 순응도]
    //아직 데이터가 없지만, 향후 사용자가 약을 잘 챙겨먹는지, 자주 까먹는지 등의 정보가 들어갈 예정입니다.
    

    아래 형식으로 답해주세요:
    ✅ 추천 약: (약 이름)
    이유: (1~2문장으로 간략히 설명)
    
    현재 복용중인 약 정보가 없을 경우 사용자 기본정보로 사용자의 상태를 추측하고 약 추천 해주세요
    ex) 60대 남성은 어느 영양소가 평균적으로 부족하니 그걸 보충할 수 있는 일반의약품을 추천해달라 등
    """

    return call_chatgpt(prompt, api_key=api_key, model=model)
