# Backend Core

`backend-core`는 PillMate의 DB 관리와 REST API를 담당하는 서비스입니다.

## Table Design

- `users`: 사용자 기본 정보와 로그인용 해시 비밀번호 저장
- `medications`: 약 마스터 데이터 저장
- `user_medications`: 사용자와 약의 복용 관계 저장

## Endpoints

- `GET /health`
- `POST /users`
- `GET /users`
- `POST /medications`
- `GET /medications`
- `POST /users/{user_id}/medications`
- `GET /users/{user_id}/medications`

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
