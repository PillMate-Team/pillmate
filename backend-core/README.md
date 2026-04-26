# Backend Core

`backend-core` is the FastAPI service responsible for PillMate's core database-backed REST API.

## Table Design

- `users`: user profile and login-related data
- `medications`: medication master data
- `user_medications`: medications assigned to each user

## Endpoints

- `GET /health`
- `POST /users`
- `GET /users`
- `GET /users/{user_id}`
- `PATCH /users/{user_id}`
- `DELETE /users/{user_id}`
- `POST /medications`
- `GET /medications`
- `GET /medications/item-seq/{item_seq}`
- `GET /medications/{medication_id}`
- `PATCH /medications/{medication_id}`
- `DELETE /medications/{medication_id}`
- `POST /users/{user_id}/medications`
- `POST /users/{user_id}/medications/by-item-seq`
- `GET /users/{user_id}/medications`
- `GET /users/{user_id}/medications/{user_medication_id}`
- `PATCH /users/{user_id}/medications/{user_medication_id}`
- `DELETE /users/{user_id}/medications/{user_medication_id}`

`GET /medications` supports an optional `q` query parameter for medication name or manufacturer search.
User medication responses include nested medication details so clients can render a user's medication list without an additional lookup.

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
