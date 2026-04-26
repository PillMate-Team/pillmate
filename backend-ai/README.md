# Backend AI

`backend-ai` provides the AI-facing REST API used by the frontend for OCR-based medication analysis and interaction checks.

## Run

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

## Endpoints

- `GET /health`
- `POST /analyze/image`
- `POST /analyze/text`
- `POST /interactions`

## Example Requests

Analyze a prescription image with multipart upload:

```powershell
curl -X POST "http://127.0.0.1:8000/analyze/image" `
  -F "file=@test_samples/sample2.jpg" `
  -F "user_id=test_user" `
  -F "save_to_db=false"
```

Analyze already extracted OCR text:

```json
POST /analyze/text
{
  "extracted_text": "약봉투 OCR 결과 텍스트",
  "user_id": "test_user",
  "save_to_db": false
}
```

Check interaction risk from explicit drug names:

```json
POST /interactions
{
  "drug_names": ["삼아케토티펜정", "슈다페드정"]
}
```
