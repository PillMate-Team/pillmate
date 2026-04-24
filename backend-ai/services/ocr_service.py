import json
import time
import uuid

import requests


def extract_text_from_image(image_path: str, clova_url: str, clova_secret: str) -> str:
    request_json = {
        "images": [{"format": "jpg", "name": "demo"}],
        "requestId": str(uuid.uuid4()),
        "version": "V2",
        "timestamp": int(round(time.time() * 1000)),
    }

    try:
        image_file = open(image_path, "rb")
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"'{image_path}' 파일을 찾을 수 없습니다.") from exc

    with image_file:
        files = [("file", image_file)]
        response = requests.post(
            clova_url,
            headers={"X-OCR-SECRET": clova_secret},
            data={"message": json.dumps(request_json).encode("UTF-8")},
            files=files,
            timeout=30,
        )

    response.raise_for_status()
    data = response.json()
    fields = data.get("images", [{}])[0].get("fields", [])
    return " ".join(field.get("inferText", "") for field in fields).strip()
