from app.database import Base, engine
from app.models import medication, user, user_medication  # noqa: F401


def setup_db():
    Base.metadata.create_all(bind=engine)
    print("✅ SQLAlchemy 메타데이터 기준으로 테이블 생성을 완료했습니다.")

if __name__ == "__main__":
    setup_db()
