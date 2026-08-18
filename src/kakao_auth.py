"""카카오 로그인 1회성 인증 스크립트 ('나에게 보내기' 권한 획득용).

사용법:
    1) https://developers.kakao.com 에서 애플리케이션 생성
    2) [내 애플리케이션 > 앱 설정 > 카카오 로그인] 활성화, Redirect URI 등록
       (.env의 KAKAO_REDIRECT_URI와 동일한 값으로)
    3) [카카오 로그인 > 동의항목]에서 "카카오톡 메시지 전송"(talk_message) 동의항목을
       활성화 (검수 전 앱이라면 [앱 설정 > 팀원 관리]에 본인 카카오계정을
       컨슈머(테스터)로 등록해야 동작함)
    4) .env 에 KAKAO_REST_API_KEY, KAKAO_REDIRECT_URI 입력
    5) `python -m src.kakao_auth` 실행 후 화면 안내에 따라 진행
"""
from __future__ import annotations

import json
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from . import config

AUTHORIZE_URL = "https://kauth.kakao.com/oauth/authorize"
TOKEN_URL = "https://kauth.kakao.com/oauth/token"


def main() -> None:
    if not config.KAKAO_REST_API_KEY or not config.KAKAO_REDIRECT_URI:
        raise SystemExit(
            ".env에 KAKAO_REST_API_KEY, KAKAO_REDIRECT_URI를 먼저 입력하세요."
        )

    params = {
        "client_id": config.KAKAO_REST_API_KEY,
        "redirect_uri": config.KAKAO_REDIRECT_URI,
        "response_type": "code",
        "scope": "talk_message",
    }
    auth_url = f"{AUTHORIZE_URL}?{urlencode(params)}"

    print("아래 URL을 브라우저에서 열고 카카오 계정으로 로그인/동의하세요:\n")
    print(auth_url)
    print(
        "\n로그인 후 리디렉션되는 주소(Redirect URI로 시작, 예: "
        "https://example.com/oauth?code=XXXX) 전체를 주소창에서 복사해 "
        "아래에 붙여넣으세요."
        "\n(리디렉션된 페이지 자체가 오류/빈 화면이어도 괜찮습니다. "
        "주소창의 URL만 복사하면 됩니다)"
    )
    redirected = input("\n리디렉션된 URL 또는 code 값 입력: ").strip()

    if redirected.startswith("http"):
        code = parse_qs(urlparse(redirected).query).get("code", [None])[0]
    else:
        code = redirected or None

    if not code:
        raise SystemExit("code 값을 찾을 수 없습니다. 다시 시도해주세요.")

    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "client_id": config.KAKAO_REST_API_KEY,
            "redirect_uri": config.KAKAO_REDIRECT_URI,
            "code": code,
        },
        timeout=10,
    )
    if resp.status_code != 200:
        raise SystemExit(f"토큰 발급 실패: {resp.status_code} {resp.text}")

    token = resp.json()
    config.KAKAO_TOKEN_PATH.write_text(
        json.dumps(token, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n토큰 저장 완료: {config.KAKAO_TOKEN_PATH}")
    print("이제 `python -m src.main` 을 실행해 테스트해보세요.")


if __name__ == "__main__":
    main()
