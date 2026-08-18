"""카카오톡 '나에게 보내기' 알림.

사전 준비 (최초 1회, 프로젝트 루트에서 실행):
    python get_kakao_token.py
위 스크립트가 KAKAO_REFRESH_TOKEN을 발급해서 .env에 저장해줍니다.
"""
from __future__ import annotations

import json
import re

import requests

from . import config

TOKEN_URL = "https://kauth.kakao.com/oauth/token"
SEND_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"

_access_token_cache = {"token": None}


class KakaoNotifyError(Exception):
    pass


def _update_env_refresh_token(new_refresh_token: str):
    """카카오는 가끔 refresh_token을 재발급한다. .env 파일에 반영해 다음 실행에도 쓰이게 한다."""
    if not config.ENV_PATH.exists():
        return
    text = config.ENV_PATH.read_text(encoding="utf-8")
    if "KAKAO_REFRESH_TOKEN=" in text:
        text = re.sub(
            r"KAKAO_REFRESH_TOKEN=.*", f"KAKAO_REFRESH_TOKEN={new_refresh_token}", text
        )
    else:
        text += f"\nKAKAO_REFRESH_TOKEN={new_refresh_token}\n"
    config.ENV_PATH.write_text(text, encoding="utf-8")


def _refresh_access_token() -> str:
    if not config.KAKAO_REST_API_KEY or not config.KAKAO_REFRESH_TOKEN:
        raise KakaoNotifyError(
            "KAKAO_REST_API_KEY 또는 KAKAO_REFRESH_TOKEN이 없습니다. "
            "python get_kakao_token.py 를 먼저 실행하세요."
        )
    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "client_id": config.KAKAO_REST_API_KEY,
            "refresh_token": config.KAKAO_REFRESH_TOKEN,
        },
        timeout=10,
    )
    data = resp.json()
    if "access_token" not in data:
        raise KakaoNotifyError(f"카카오 토큰 갱신 실패: {data}")
    if "refresh_token" in data:
        _update_env_refresh_token(data["refresh_token"])
    _access_token_cache["token"] = data["access_token"]
    return data["access_token"]


def send_text(text: str, web_url: str | None = None):
    token = _access_token_cache["token"] or _refresh_access_token()

    template_object = {
        "object_type": "text",
        "text": text[:200],
        "link": {"web_url": web_url or "https://www.g2b.go.kr", "mobile_web_url": web_url or "https://www.g2b.go.kr"},
    }
    if web_url:
        template_object["button_title"] = "공고 보기"

    def _post(access_token):
        return requests.post(
            SEND_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            data={"template_object": json.dumps(template_object, ensure_ascii=False)},
            timeout=10,
        )

    resp = _post(token)
    if resp.status_code == 401:
        token = _refresh_access_token()
        resp = _post(token)

    if resp.status_code != 200:
        raise KakaoNotifyError(f"카카오톡 전송 실패({resp.status_code}): {resp.text}")


def notify_new_bid(bid: dict):
    text = (
        f"[새 입찰공고: {bid['keyword']}]\n"
        f"{bid['bid_ntce_nm']}\n"
        f"공고기관: {bid.get('ntce_instt_nm') or '-'}\n"
        f"마감: {bid.get('bid_clse_dt') or '-'}"
    )
    send_text(text, bid.get("detail_url"))
