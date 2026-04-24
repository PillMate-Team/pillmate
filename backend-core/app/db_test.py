import pymysql
# 비밀번호 암호화를 위해 bcrypt
import bcrypt 

def register_user(name, birth_year, gender, email, password):
    # 1. 비밀번호 암호화 (Hashing)
    # 입력받은 문자열 비밀번호를 바이트로 변환 후 해싱
    salt = bcrypt.gensalt()
    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), salt)

    conn = pymysql.connect(
        host='127.0.0.1', user='root', password='0000', db='pillmate', charset='utf8mb4'
    )
    
    try:
        with conn.cursor() as cursor:
            # 2. DB에 데이터 삽입
            sql = """
            INSERT INTO Users (name, birth_year, gender, email, password_hash)
            VALUES (%s, %s, %s, %s, %s);
            """
            cursor.execute(sql, (name, birth_year, gender, email, hashed_pw))
            conn.commit()
            print(f"🎉 {name}님, 회원가입이 완료되었습니다!")
            
    except pymysql.err.IntegrityError:
        print("❌ 이미 가입된 이메일 주소입니다.")
    finally:
        conn.close()

# ==========================================
# 실제 테스트 실행 명령어
# ==========================================
if __name__ == "__main__":
    print("🚀 테스트 회원가입을 시작합니다...")
    
    # 데이터 삽입
    register_user('문다민', 2001, 'M', 'plppl131@naver.com', '20010322')
    
    print("✅ 모든 작업이 끝났습니다!")