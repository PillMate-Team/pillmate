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

For a fresh RDS instance, create a MySQL database named `pillmate` first.
Set `DATABASE_URL` in the local `.env` to the new endpoint, database, and DB
credentials (for example, `mysql+pymysql://USER:PASSWORD@HOST:3306/pillmate`).
The RDS instance identifier does not create the MySQL database. Then run
`python -m app.db_setup` from `backend-core` to create the application tables,
including the temporary `pill_boxes` table used by `backend-ai`. Keep `.env`
out of Git. `backend-ai` needs the same host, database, user, and password in
its own `.env` (`DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_PORT`).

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
