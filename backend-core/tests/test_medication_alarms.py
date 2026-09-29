import os
import unittest
from datetime import datetime

# Never load the developer's database (including an RDS URL) in tests.
os.environ["DATABASE_URL"] = "sqlite://"

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
import app.models  # noqa: F401
from app.models.medication import Medication
from app.models.medication_schedule import MedicationSchedule
from app.models.user import User
from app.models.user_medication import UserMedication
from app.routers.medication_schedules import router


class MedicationAlarmTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine)
        with self.sessions() as db:
            db.add_all([
                User(id=1, name="First", email="first@example.com", password_hash="unused"),
                User(id=2, name="Second", email="second@example.com", password_hash="unused"),
                Medication(id=1, item_seq="test-drug", drug_name="테스트약"),
            ])
            db.flush()
            db.add(UserMedication(id=1, user_id=1, medication_id=1))
            db.commit()

        def test_db():
            with self.sessions() as db:
                yield db

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = test_db
        self.client = TestClient(app, raise_server_exceptions=False)
        self.url = "/users/1/medication-schedules"

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def create_schedule(self, **overrides):
        payload = {"user_medication_id": 1, "scheduled_time": "08:00:00"}
        payload.update(overrides)
        response = self.client.post(self.url, json=payload)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_legacy_create_defaults_alarm_on_and_supports_multiple_times(self):
        morning = self.create_schedule()
        evening = self.create_schedule(scheduled_time="20:00:00")
        self.assertIs(morning.get("alarm_enabled"), True)
        self.assertNotEqual(morning["id"], evening["id"])
        self.assertEqual(len(self.client.get(self.url).json()), 2)

    def test_create_muted_schedule_and_filter_without_hiding_from_general_list(self):
        muted = self.create_schedule(alarm_enabled=False)
        active = self.create_schedule(scheduled_time="20:00:00")
        self.assertIs(muted.get("alarm_enabled"), False)
        self.assertEqual(len(self.client.get(self.url).json()), 2)
        self.assertEqual(
            [s["id"] for s in self.client.get(self.url, params={"alarm_enabled": True}).json()],
            [active["id"]],
        )
        self.assertEqual(
            [s["id"] for s in self.client.get(self.url, params={"alarm_enabled": False}).json()],
            [muted["id"]],
        )

    def test_muting_preserves_today_schedule_and_taken_record(self):
        schedule = self.create_schedule()
        with self.sessions() as db:
            db.get(MedicationSchedule, schedule["id"]).created_at = datetime(2020, 1, 1)
            db.commit()
        detail_url = f"{self.url}/{schedule['id']}"
        status_url = f"/users/1/today-medications/{schedule['id']}/status?target_date=2020-01-02"
        response = self.client.post(status_url, json={"status": "taken"})
        self.assertEqual(response.status_code, 200, response.text)
        log = response.json()
        response = self.client.patch(detail_url, json={"alarm_enabled": False})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIs(response.json().get("alarm_enabled"), False)
        self.assertIs(response.json()["enabled"], True)
        self.assertIs(self.client.get(detail_url).json().get("alarm_enabled"), False)
        today = self.client.get("/users/1/today-medications?target_date=2020-01-02").json()
        self.assertEqual(len(today), 1)
        self.assertEqual(today[0]["log"], log)
        self.assertEqual(today[0]["status"], "taken")
        summary = self.client.get("/users/1/medication-adherence?end_date=2020-01-02").json()
        self.assertEqual(summary["taken_count"], 1)
        response = self.client.patch(detail_url, json={"alarm_enabled": True})
        self.assertIs(response.json().get("alarm_enabled"), True)

    def test_edit_time_retains_alarm_setting_and_delete_removes_schedule(self):
        schedule = self.create_schedule(alarm_enabled=False)
        url = f"{self.url}/{schedule['id']}"
        response = self.client.patch(url, json={"scheduled_time": "09:30:00"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["scheduled_time"], "09:30:00")
        self.assertIs(response.json().get("alarm_enabled"), False)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_schedule_activation_and_alarm_setting_are_independent(self):
        schedule = self.create_schedule(enabled=False, alarm_enabled=True)
        self.assertEqual(self.client.get(self.url, params={"enabled": True, "alarm_enabled": True}).json(), [])
        response = self.client.patch(f"{self.url}/{schedule['id']}", json={"enabled": True})
        self.assertIs(response.json().get("alarm_enabled"), True)

    def test_other_user_cannot_read_update_delete_or_create_for_owned_medication(self):
        schedule = self.create_schedule()
        url = f"/users/2/medication-schedules/{schedule['id']}"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, json={"alarm_enabled": False}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertEqual(self.client.post("/users/2/medication-schedules", json={
            "user_medication_id": 1, "scheduled_time": "08:00:00",
        }).status_code, 404)
        self.assertEqual(self.client.get("/users/999/medication-schedules").status_code, 404)

    def test_null_required_fields_rejected_without_changing_stored_schedule(self):
        schedule = self.create_schedule()
        url = f"{self.url}/{schedule['id']}"
        for field in ("scheduled_time", "enabled", "alarm_enabled"):
            with self.subTest(field=field):
                response = self.client.patch(url, json={field: None})
                self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.client.get(url).json()["scheduled_time"], "08:00:00")

    def test_invalid_clock_times_rejected_on_create_and_update(self):
        schedule = self.create_schedule()
        for value in ("25:00:00", "08:00:00+09:00", "08:00:01", "08:00:00.123"):
            with self.subTest(value=value):
                payload = {"user_medication_id": 1, "scheduled_time": value}
                self.assertEqual(self.client.post(self.url, json=payload).status_code, 422)
                response = self.client.patch(f"{self.url}/{schedule['id']}", json={"scheduled_time": value})
                self.assertEqual(response.status_code, 422, response.text)


if __name__ == "__main__":
    unittest.main()
