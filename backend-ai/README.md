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

## Service structure

`services/` contains eight modules (excluding `__init__.py`):

| Module | Responsibility |
| --- | --- |
| `ocr_service.py` | Image OCR, shared upload handling, text analysis and summaries |
| `ocr_registration_service.py` | Candidates, selected-drug checks, registration and schedules |
| `drug_info_service.py` | Drug search, details and item-code lookup |
| `interaction_service.py` | DUR requests, combination checks and analysis pipeline |
| `chat_service.py` | Patient context orchestration, prompts and chat answers |
| `ai_service.py` | Shared LLM calls, name extraction, summaries and DUR explanation |
| `core_client.py` | Backend-core HTTP requests and error handling |
| `db_service.py` | Existing direct DB reads/writes; migration is a separate task |

`main.py` defines HTTP endpoints and `api_models.py` defines request/response models.
`interaction_runner.py` is a CLI entry point; `main_logic.py` runs the OCR example.
Import service functions directly; the old `api_services.py` facade was removed.

The refactor preserves HTTP contracts, prompts and persistence behavior.
Backend-core and frontend changes are not required.

## Offline checks

Run from `backend-ai` using the project environment:

```powershell
python -m unittest discover -s tests -v
python interaction_runner.py --help
```

Tests mock external services and block real HTTP/DB requests. Live integration
with RDS, backend-core, OCR, drug APIs and the LLM still needs separate validation.
