import os
from pathlib import Path


def _get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


BASE_DIR = Path(__file__).resolve().parent


CLOVA_URL = _get_env(
    "CLOVA_URL",
    "https://594h3g77j7.apigw.ntruss.com/custom/v1/51476/672f44131c4151b762e1a4d59ac058073274c863909008222e84adeb33649692/general",
)
CLOVA_SECRET = _get_env("CLOVA_SECRET", "VFVObndnc0F0UlhncHJqd1JxWWNOYlRSZmpGWEtTUUg=")
DRUG_API_KEY = _get_env("DRUG_API_KEY", "2b1be0228135f830b71aa6ed8aa09eaf49c270de382b5e5eb85d9cead6c45a3b")
OPENAI_API_KEY = _get_env(
    "OPENAI_API_KEY",
    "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",
)
DB_HOST = _get_env("DB_HOST", "pillmate-db.cpsymkuu20q8.eu-north-1.rds.amazonaws.com")
DB_USER = _get_env("DB_USER", "ansekals1")
DB_PASSWORD = _get_env("DB_PASSWORD", "eOONPtZjxK1mpHRNBLWs")
DB_NAME = _get_env("DB_NAME", "pillmate_db")
DB_PORT = int(_get_env("DB_PORT", "3306"))
IMAGE_PATH = _get_env("IMAGE_PATH", str(BASE_DIR / "test_samples" / "sample2.jpg"))
OPENAI_MODEL = _get_env("OPENAI_MODEL", "gpt-4o-mini")
DEFAULT_USER_ID = _get_env("DEFAULT_USER_ID", "test_user")
