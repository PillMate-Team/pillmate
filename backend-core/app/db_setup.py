import pymysql

def setup_cloud_db():
    print("🚀 AWS RDS 클라우드 DB 연결 및 테이블 세팅 시작...\n")
    try:
        # DB 연결 시도 (만약 pillmate_db가 아직 없다면 에러가 날 수 있어서 일단 mysql 기본 DB로 접속)
        conn = pymysql.connect(
            host='pillmate-db.cpsymkuu20q8.eu-north-1.rds.amazonaws.com',
            user='ansekals1',
            password='eOONPtZjxK1mpHRNBLWs',
            charset='utf8mb4',
            port=3306
        )
        cursor = conn.cursor()
        
        # 1. pillmate_db 데이터베이스 만들기 (없으면)
        cursor.execute("CREATE DATABASE IF NOT EXISTS pillmate_db CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;")
        cursor.execute("USE pillmate_db;")
        print("✅ 1단계: 'pillmate_db' 데이터베이스 생성/선택 완료!")
        
        # 2. user_pills 테이블 만들기 (없으면)
        table_sql = """
        CREATE TABLE IF NOT EXISTS user_pills (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id VARCHAR(50) DEFAULT 'test_user',
            drug_name VARCHAR(100) NOT NULL,
            efficacy TEXT,
            warning TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        cursor.execute(table_sql)
        conn.commit()
        print("✅ 2단계: 'user_pills' 테이블 세팅 완료! 이제 데이터를 받을 준비가 끝났습니다.")
        
    except Exception as e:
        print(f"❌ [에러 발생] 연결이나 세팅 중 문제가 생겼습니다: {e}")
    finally:
        if 'conn' in locals() and conn.open:
            cursor.close()
            conn.close()

if __name__ == "__main__":
    setup_cloud_db()