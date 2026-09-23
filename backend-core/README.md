# Backend Core

`backend-core` is the FastAPI service responsible for PillMate's database-backed REST API.

## Structure

- `app/main.py`: creates the FastAPI app, configures CORS, creates database tables, and registers routers.
- `app/config.py`: environment-backed application and database settings.
- `app/database.py`, `app/db_setup.py`: SQLAlchemy engine, sessions, and metadata setup.
- `app/models/`, `app/schemas/`, `app/routers/`, `app/services/`: persistence models, request/response schemas, HTTP endpoints, and business logic.
- `app/utils/pdf_generator.py`: health report PDF generation.

## API

- `GET /health`
- `POST /auth/login`
- `POST /users`, `GET /users`, `GET /users/{user_id}`, `PATCH /users/{user_id}`, `DELETE /users/{user_id}`
- `POST /medications`, `GET /medications`, `GET /medications/item-seq/{item_seq}`, `GET /medications/{medication_id}`, `PATCH /medications/{medication_id}`, `DELETE /medications/{medication_id}`
- `GET /medications` accepts an optional `q` query parameter to search drug names and manufacturers.
- `POST /users/{user_id}/medications`, `POST /users/{user_id}/medications/by-item-seq`, `POST /users/{user_id}/medications/from-external`
- `GET /users/{user_id}/medications`, `GET /users/{user_id}/medications/{user_medication_id}`, `PATCH /users/{user_id}/medications/{user_medication_id}`, `DELETE /users/{user_id}/medications/{user_medication_id}`
- `GET /api/reports/pdf/{user_id}`

Medication adherence and schedule endpoints are not implemented yet. The report currently includes medication data and placeholder adherence values.

## Branches

The feature branches are based on `develop` and group the existing backend-core code by responsibility:

| Branch | Scope |
| --- | --- |
| `feature/backend-core-base` | FastAPI setup, configuration, database, model registration, and shared structure |
| `feature/backend-core-user` | User CRUD and login |
| `feature/backend-core-medication` | Medication catalog CRUD and search |
| `feature/backend-core-user-medication` | Assigning and managing medications for a user |
| `feature/backend-core-report` | Health report data and PDF generation |

These branches were created from the same existing snapshot. They are starting points for future feature-specific commits; creating Git branches does not move existing commits or split already implemented code. Merge each completed feature branch back into `develop`.

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

If `.venv\Scripts\python.exe` does not launch correctly on Windows, recreate the virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```