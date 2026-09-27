"""HTTP access to backend-core; no analysis or database access."""
from __future__ import annotations

import requests
from fastapi import HTTPException, status

from config import BACKEND_CORE_URL


def fetch_patient_context_from_core(user_id: int | str) -> dict:
    core_url = BACKEND_CORE_URL.rstrip("/")
    try:
        response = requests.get(f"{core_url}/api/reports/ai-context/{user_id}", timeout=10)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core 환자 컨텍스트 조회에 실패했습니다: {exc}",
        ) from exc

    if response.status_code == 404:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"backend-core 환자 컨텍스트 조회 실패: {response.text}",
        )

    return response.json()


def request_core(
    method: str,
    path: str,
    *,
    connection_error_prefix: str = "backend-core 요청에 실패했습니다",
    response_error_prefix: str = "backend-core 요청 실패",
    **kwargs,
) -> requests.Response:
    core_url = BACKEND_CORE_URL.rstrip("/")
    try:
        response = requests.request(method, f"{core_url}{path}", timeout=10, **kwargs)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{connection_error_prefix}: {exc}",
        ) from exc

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{response_error_prefix}: {response.text}",
        )
    return response


def create_chat_session_in_core(user_id: int | str, title: str | None = None) -> int:
    response = request_core(
        "POST",
        "/chat/sessions",
        json={"user_id": int(user_id), "title": title},
    )
    return int(response.json()["id"])


def fetch_chat_session_from_core(session_id: int) -> dict:
    return request_core("GET", f"/chat/sessions/{session_id}").json()


def save_chat_message_to_core(session_id: int, role: str, content: str) -> None:
    request_core(
        "POST",
        f"/chat/sessions/{session_id}/messages",
        json={"role": role, "content": content},
    )
