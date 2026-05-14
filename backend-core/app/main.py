from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.database import Base, engine
import app.models  # noqa: F401
from app.routers import auth, health, medications, reports, user_medications, users,alarm,recommend


Base.metadata.create_all(bind=engine)

app = FastAPI(title=Settings().app_name, version=Settings().app_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=Settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(medications.router)
app.include_router(user_medications.router)
app.include_router(alarm.router)
app.include_router(reports.router)
app.include_router(recommend.router)