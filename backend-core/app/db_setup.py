from app.database import Base, engine
from sqlalchemy import inspect, text
import app.models  # noqa: F401


def setup_db():
    Base.metadata.create_all(bind=engine)
    # create_all does not add columns to existing tables. This additive upgrade
    # supports both the local SQLite database and the deployed MySQL database.
    with engine.begin() as connection:
        columns = inspect(connection).get_columns("medication_schedules")
        if not any(column["name"] == "alarm_enabled" for column in columns):
            connection.execute(text(
                "ALTER TABLE medication_schedules "
                "ADD COLUMN alarm_enabled BOOLEAN NOT NULL DEFAULT TRUE"
            ))
    print("Database tables and medication alarm settings are ready.")

if __name__ == "__main__":
    setup_db()
