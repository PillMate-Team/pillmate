# Medication Chatbot

## Purpose
The medication chatbot provides safe medication consultation support. It should use patient context first, then read conversation history, then answer the user's current message.

It must not diagnose or prescribe.

## Current API
```text
POST /chat/medication-advice
```

Service:
```text
backend-ai
```

## Current Flow
1. Frontend sends `user_id` or `session_id` with user message.
2. If patient context is missing, backend-ai fetches:
   ```text
   backend-core GET /api/reports/ai-context/{user_id}
   ```
3. If `session_id` exists, backend-ai fetches previous chat messages from backend-core.
4. backend-ai builds OpenAI prompt.
5. User message is saved to `chat_messages`.
6. AI response is generated.
7. AI response is saved to `chat_messages`.
8. API returns answer and `session_id`.

## Request Examples

First message:
```json
{
  "user_id": 3,
  "message": "두통이 있는데 약 뭐 먹어도 돼?",
  "save_history": true
}
```

Follow-up:
```json
{
  "session_id": 1,
  "message": "그럼 이부프로펜은 어때?",
  "save_history": true
}
```

## Fixed Answer Format
The answer should use these sections:
- 확인한 환자 상태
- 주의해야 할 점
- 일반적으로 고려할 수 있는 성분/약
- 피해야 할 약 또는 조합
- 상담이 필요한 경우

## Current Frontend Test Screen
Location:
```text
frontend/
```

Test URL:
```text
http://127.0.0.1:5501
```

The frontend parses the fixed answer format and displays sections as readable cards.

## Safety Rules
- Do not diagnose.
- Do not prescribe.
- Do not recommend arbitrary use of prescription-only medication.
- Check current medications, allergies, chronic diseases, and current conditions first.
- Recommend doctor/pharmacist consultation for severe or persistent symptoms.
- Use easy Korean.

## Next Tasks
- [x] Add danger symptom detection.
- [x] Add automatic drug name extraction from user message.
- [x] If new drug is detected, compare it with current user medications.
- [x] Connect DUR interaction check inside chatbot flow.
- [x] Add structured JSON answer option for Flutter.
- [ ] Add session list UI in Flutter.
- [ ] Add session delete/archive API later.

## Priority 3 Response Additions
- `danger_symptoms`: detected safety signals with guidance.
- `drug_check`: detected new drugs, existing medications, checked drug list, item codes, DUR warnings, AI interaction report, and status.
- `structured_answer`: returned when `include_structured_response` is `true`; shaped for Flutter cards.

## OCR Registration Flow
OCR registration is now separate from interaction analysis.

APIs:
```text
POST /ocr/candidates/image
POST /ocr/candidates/text
POST /ocr/interaction-check
POST /ocr/register-selection
```

Flow:
1. OCR extracts text.
2. AI extracts possible drug names.
3. Drug API returns registration candidates.
4. Flutter lets the user select candidates.
5. backend-ai checks selected drugs against current user medications.
6. Flutter shows `safe`, `caution`, or `risk`.
7. User confirms the result.
8. backend-ai saves selected medications through backend-core `/users/{user_id}/medications/from-external`.

Registration guard:
- `/ocr/register-selection` requires `interaction_confirmed: true`.
- Without confirmation, it returns `409` with an `interaction_check` payload.

## LLM Notes
- The chatbot should be the final center of medication recommendation/advice.
- The duplicate `backend-core /api/recommend/recommend/{user_id}` flow has been removed.
