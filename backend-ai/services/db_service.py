import pymysql

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER


def parse_summary_text(summary_text: str) -> tuple[str, str]:
    parts = summary_text.split("⚠️ 주의할 점은요?:")
    efficacy = parts[0].replace("✅ 어떤 약인가요?:", "").strip()
    warning = parts[1].strip() if len(parts) > 1 else ""
    return efficacy, warning


def save_pill_to_db(
    user_id: str,
    item_seq: str | None,
    drug_name: str,
    summary_text: str,
    *,
    host: str,
    user: str,
    password: str,
    db_name: str,
    port: int,
) -> None:
    safe_item_seq = item_seq or f"UNKNOWN_{drug_name}"
    efficacy, warning = parse_summary_text(summary_text)

    db = None
    try:
        db = pymysql.connect(
            host=host,
            user=user,
            password=password,
            db=db_name,
            charset="utf8mb4",
            port=port,
        )

        with db.cursor() as cursor:
            cursor.execute(
                """
                INSERT IGNORE INTO medications (item_seq, drug_name, efficacy, warning)
                VALUES (%s, %s, %s, %s)
                """,
                (safe_item_seq, drug_name, efficacy, warning),
            )

            cursor.execute(
                "SELECT id FROM pill_boxes WHERE user_id = %s AND item_seq = %s",
                (user_id, safe_item_seq),
            )
            existing_pill = cursor.fetchone()

            if not existing_pill:
                cursor.execute(
                    """
                    INSERT INTO pill_boxes (user_id, item_seq)
                    VALUES (%s, %s)
                    """,
                    (user_id, safe_item_seq),
                )
                print(f"    [신규 등록 완료] '{drug_name}' ({safe_item_seq}) 약통에 저장했습니다!")
            else:
                print(f"    [중복 통과] '{drug_name}'(은)는 이미 내 약통에 존재합니다. (저장 생략)")

        db.commit()
    except pymysql.err.IntegrityError as exc:
        print(f"    [DB 참조 에러] user_id가 users 테이블에 없거나 데이터가 꼬였습니다: {exc}")
        if db and db.open:
            db.rollback()
        raise
    except Exception as exc:
        print(f"    [클라우드 DB 저장 에러] {exc}")
        if db and db.open:
            db.rollback()
        raise
    finally:
        if db and db.open:
            db.close()


def get_user_pills(user_id: str) -> list[str]:
    conn = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        port=DB_PORT,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT m.drug_name
                FROM pill_boxes pb
                JOIN medications m ON pb.item_seq = m.item_seq
                WHERE pb.user_id = %s
                ORDER BY pb.id ASC
                """,
                (user_id,),
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()
