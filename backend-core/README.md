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

## Medication alarm settings

The mobile app schedules daily local notifications from the medication schedule
API. `enabled` controls the medication schedule itself; `alarm_enabled` controls
only its notification. Setting `alarm_enabled` to `false` preserves the schedule,
today's medication list, adherence reporting, and existing intake records.
Both fields default to `true` when creating a schedule. Each intake time is a
separate schedule, so one medication can have several daily alarms.

| Operation | API |
| --- | --- |
| Create | `POST /users/{user_id}/medication-schedules` |
| List all schedules, including muted ones | `GET /users/{user_id}/medication-schedules` |
| List schedules eligible for alarms | `GET /users/{user_id}/medication-schedules?enabled=true&alarm_enabled=true` |
| Read one | `GET /users/{user_id}/medication-schedules/{schedule_id}` |
| Change time or toggle alarm | `PATCH /users/{user_id}/medication-schedules/{schedule_id}` |
| Delete schedule | `DELETE /users/{user_id}/medication-schedules/{schedule_id}` |

Create example:

```json
{
  "user_medication_id": 1,
  "scheduled_time": "08:30:00",
  "meal_timing": "식후",
  "enabled": true,
  "alarm_enabled": true
}
```

Mute without removing the medication schedule:

```http
PATCH /users/1/medication-schedules/10
Content-Type: application/json

{"alarm_enabled": false}
```

Times are local daily clock times interpreted by the mobile app in `Asia/Seoul`.
Use `HH:MM` or `HH:MM:00`; timezone offsets, nonzero seconds, and fractional
seconds are rejected because mobile reminders use minute precision. In PATCH,
omit fields to retain their values. Explicit `null` for `scheduled_time`,
`enabled`, or `alarm_enabled` returns 422. Nullable notes such as `meal_timing`
can still be cleared. A medication/schedule outside the requested user's scope
returns 404. These checks follow the existing user-ID-based API; they do not add
authentication or verify the caller's identity.

### Frontend integration

Implemented in the Flutter app:

- `schedule_page.dart`: each scheduled medication card has a bell toggle
  (🔔 on / 🔕 off). Tapping it sends `PATCH {"alarm_enabled": ...}`, then
  reserves or cancels that schedule's device notification. On failure the
  toggle reverts.
- `dashboard_page.dart`: syncs notifications from
  `?enabled=true&alarm_enabled=true`.
- `NotificationService.rescheduleAll`: also skips schedules whose
  `alarm_enabled` is false (missing is treated as true).

Integration rules:

- Send `PATCH` with `{"alarm_enabled": false}` to mute or `true` to unmute.
- Reserve notifications only when both `enabled` and `alarm_enabled` are true.
  For compatibility with older server responses, treat a missing `alarm_enabled`
  field as true.
- After a time change, toggle, or deletion, cancel stale device notifications
  and reschedule from the latest server list. The filtered list endpoint above
  can provide only schedules eligible for alarms.
- Keep using the unfiltered schedule list for calendar and medication views,
  so muted medications remain visible.

The backend
cannot cancel a notification already on a device. The older `/alarm/*` API is
unchanged; the current mobile flow uses `/medication-schedules`.

### Database upgrade and tests

Application startup (`app/main.py`) calls `setup_db()`, so starting the server
upgrades an existing database automatically. To upgrade or test manually, run
the following from `backend-core`, with `DATABASE_URL` pointing at the intended DB:

```bash
python -m app.db_setup
python -X utf8 -m unittest discover -s tests -v
```

`db_setup` creates fresh tables and adds `alarm_enabled BOOLEAN NOT NULL DEFAULT
TRUE` to an existing `medication_schedules` table on SQLite or MySQL. Existing
rows retain their data and start with alarms enabled. Rerunning setup preserves
any saved alarm preferences, so running it on every startup is safe.
Tests use isolated in-memory SQLite databases and do not connect to `.env`'s DB.

## Server setup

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
