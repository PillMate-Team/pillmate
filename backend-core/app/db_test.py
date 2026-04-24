from app.database import SessionLocal
from app.schemas.user import UserCreate
from app.services.user_service import create_user


def register_user_for_test():
    db = SessionLocal()
    try:
        user = create_user(
            db,
            UserCreate(
                name="테스트유저",
                birth_year=2001,
                gender="M",
                email="test@example.com",
                password="1234",
            ),
        )
        print(f"✅ 테스트 유저 생성 완료: {user.email}")
    finally:
        db.close()


if __name__ == "__main__":
    register_user_for_test()
