import os
from pathlib import Path

from dotenv import load_dotenv


def _get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


CLOVA_URL = _get_env("CLOVA_URL")
CLOVA_SECRET = _get_env("CLOVA_SECRET")
DRUG_API_KEY = _get_env("DRUG_API_KEY")
OPENAI_API_KEY = _get_env("OPENAI_API_KEY")
DB_HOST = _get_env("DB_HOST", "pillmate.cd8yuque81jc.ap-northeast-2.rds.amazonaws.com")
DB_USER = _get_env("DB_USER", "ansekals1")
DB_PASSWORD = _get_env("DB_PASSWORD")
DB_NAME = _get_env("DB_NAME", "pillmate_db")
DB_PORT = int(_get_env("DB_PORT", "3306"))
IMAGE_PATH = _get_env("IMAGE_PATH", str(BASE_DIR / "test_samples" / "sample2.jpg"))
OPENAI_MODEL = _get_env("OPENAI_MODEL", "gpt-4o-mini")
DEFAULT_USER_ID = _get_env("DEFAULT_USER_ID", "test_user")
BACKEND_CORE_URL = _get_env("BACKEND_CORE_URL", "http://127.0.0.1:8000")
