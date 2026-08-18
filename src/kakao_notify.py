"""카카오톡 '나에게 보내기' 메시지 발송."""
from __future__ import annotations

import json

import requests

from . import config

TOKEN_URL = "https://kauth.kakao.com/oauth/token"
SEND_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"


def _load_token() -> dict:
    if not config.KAKAO_TOKEN_PATH.exists():
        raise SystemExit(
            "카카오 인증 토큰이 없습니다. 먼저 `python -m src.kakao_auth`를 실행해 "
            "카카오톡 로그인 인증을 완료하세요."
        )
    return json.loads(config.KAKAO_TOKEN_PATH.read_text(encoding="utf-8"))


def _save_token(token: dict) -> None:
    config.KAKAO_TOKEN_PATH.write_text(
        json.dumps(token, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _refresh_access_token(token: dict) -> dict:
    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "client_id": config.KAKAO_REST_API_KEY,
            "refresh_token": token["refresh_token"],
        },
        timeout=10,
    )
    if resp.status_code != 200:
        raise RuntimeError(
            f"카카오 토큰 갱신 실패({resp.status_code}): {resp.text}\n"
            "`python -m src.kakao_auth`를 다시 실행해 재인증하세요."
        )
    new_token = resp.json()
    token["access_token"] = new_token["access_token"]
    if "refresh_token" in new_token:
        token["refresh_token"] = new_token["refresh_token"]
    _save_token(token)
    return token


def send_text(text: str, web_url: str | None = None) -> None:
    """카카오톡 '나에게 보내기'로 텍스트 메시지 전송."""
    if not config.KAKAO_REST_API_KEY:
        raise SystemExit("KAKAO_REST_API_KEY가 설정되지 않았습니다. .env를 확인하세요.")

    token = _load_token()
    link_url = web_url or "https://www.g2b.go.kr"
    template_object = {
        "object_type": "text",
        "text": text[:1000],
        "link": {"web_url": link_url, "mobile_web_url": link_url},
    }

    def _send(access_token: str) -> requests.Response:
        return requests.post(
            SEND_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            data={
                "template_object": json.dumps(template_object, ensure_ascii=False)
            },
            timeout=10,
        )

    resp = _send(token["access_token"])
    if resp.status_code == 401:
        token = _refresh_access_token(token)
        resp = _send(token["access_token"])

    if resp.status_code != 200:
        raise RuntimeError(f"카카오톡 메시지 발송 실패: {resp.status_code} {resp.text}")
