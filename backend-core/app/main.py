from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db_setup import setup_db
from app.routers import alarm, auth, chat, health, medication_schedules, medications, reports, user_medications, users

# 테이블 생성 + 기존 테이블에 새 컬럼(alarm_enabled 등) 추가
setup_db()

app = FastAPI(title=settings.app_name, version=settings.app_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(users.router)
app.include_router(medications.router)
app.include_router(user_medications.router)
app.include_router(medication_schedules.router)
app.include_router(alarm.router)
app.include_router(reports.router)
