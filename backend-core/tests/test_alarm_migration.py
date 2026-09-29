import os
import unittest

os.environ["DATABASE_URL"] = "sqlite://"

from sqlalchemy import create_engine, inspect, text

from app.database import Base
from app.db_setup import setup_db
import app.models  # noqa: F401
from unittest.mock import patch


class AlarmMigrationTests(unittest.TestCase):
    def test_setup_upgrades_existing_rows_and_can_be_repeated(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE medication_schedules (id INTEGER PRIMARY KEY, enabled BOOLEAN NOT NULL)"))
            conn.execute(text("INSERT INTO medication_schedules (id, enabled) VALUES (1, 1), (2, 0)"))
        # Substitute only the database destination; exercise the real setup command.
        with patch("app.db_setup.engine", engine):
            setup_db()
            self.assertIn("alarm_enabled", [c["name"] for c in inspect(engine).get_columns("medication_schedules")])
            with engine.begin() as conn:
                self.assertEqual(conn.execute(text("SELECT id, enabled, alarm_enabled FROM medication_schedules ORDER BY id")).all(), [(1, 1, 1), (2, 0, 1)])
                conn.execute(text("UPDATE medication_schedules SET alarm_enabled = 0 WHERE id = 1"))
            setup_db()
            with engine.connect() as conn:
                self.assertEqual(conn.execute(text("SELECT alarm_enabled FROM medication_schedules WHERE id = 1")).scalar_one(), 0)

    def test_setup_supports_fresh_database(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with patch("app.db_setup.engine", engine):
            setup_db()
            setup_db()
        columns = {c["name"]: c for c in inspect(engine).get_columns("medication_schedules")}
        self.assertFalse(columns["alarm_enabled"]["nullable"])
        self.assertIsNotNone(columns["alarm_enabled"]["default"])
