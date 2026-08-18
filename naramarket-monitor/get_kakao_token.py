"""
카카오톡 '나에게 보내기' 알림을 쓰기 위한 최초 1회 인증 스크립트.

사전 준비 (developers.kakao.com):
  1. 애플리케이션 추가 -> REST API 키를 복사해 .env의 KAKAO_REST_API_KEY에 입력
  2. [카카오 로그인] 활성화 ON
  3. [카카오 로그인 > Redirect URI]에 아래 REDIRECT_URI 값을 그대로 등록
     (기본값: https://localhost.com  -- 실제로 로딩될 필요는 없고, 주소창의 code만 씁니다)
  4. [카카오 로그인 > 동의항목]에서 "카카오톡 메시지 전송"(talk_message)을 '필수 동의'로 설정
  5. [플랫폼 > Web]에 사이트 도메인으로 REDIRECT_URI의 origin을 등록

이 스크립트를 실행하면:
  1. 브라우저에서 열어야 할 인증 URL을 출력합니다.
  2. 로그인/동의 후 리다이렉트된 주소창의 전체 URL(또는 code= 뒤의 값)을 붙여넣으면
  3. refresh_token을 발급받아 .env 파일에 자동 저장합니다.
"""
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

import requests
from dotenv import dotenv_values

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
REDIRECT_URI = "https://localhost.com"


def main():
    env = dotenv_values(ENV_PATH) if ENV_PATH.exists() else {}
    rest_api_key = env.get("KAKAO_REST_API_KEY") or input("KAKAO_REST_API_KEY를 입력하세요: ").strip()

    auth_url = "https://kauth.kakao.com/oauth/authorize?" + urlencode(
        {
            "client_id": rest_api_key,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": "talk_message",
        }
    )
    print("\n1) 아래 URL을 브라우저에서 열고 카카오 로그인/동의를 완료하세요:\n")
    print(auth_url)
    print(
        f"\n2) 리다이렉트된 후 주소창의 URL 전체(또는 code= 뒤의 값)를 복사해서 붙여넣으세요."
        f"\n   (리다이렉트 주소가 {REDIRECT_URI}로 시작하고 페이지 로딩 실패해도 괜찮습니다. 주소창 값만 필요합니다)\n"
    )
    pasted = input("붙여넣기: ").strip()

    m = re.search(r"code=([^&]+)", pasted)
    code = m.group(1) if m else pasted

    resp = requests.post(
        "https://kauth.kakao.com/oauth/token",
        data={
            "grant_type": "authorization_code",
            "client_id": rest_api_key,
            "redirect_uri": REDIRECT_URI,
            "code": code,
        },
        timeout=10,
    )
    data = resp.json()
    if "refresh_token" not in data:
        print(f"\n토큰 발급 실패: {data}", file=sys.stderr)
        sys.exit(1)

    refresh_token = data["refresh_token"]

    lines = []
    found_key = found_token = False
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if line.startswith("KAKAO_REST_API_KEY="):
                lines.append(f"KAKAO_REST_API_KEY={rest_api_key}")
                found_key = True
            elif line.startswith("KAKAO_REFRESH_TOKEN="):
                lines.append(f"KAKAO_REFRESH_TOKEN={refresh_token}")
                found_token = True
            else:
                lines.append(line)
    if not found_key:
        lines.append(f"KAKAO_REST_API_KEY={rest_api_key}")
    if not found_token:
        lines.append(f"KAKAO_REFRESH_TOKEN={refresh_token}")

    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n완료! .env에 KAKAO_REFRESH_TOKEN을 저장했습니다: {ENV_PATH}")
    print("이제 python run.py 로 모니터링을 시작할 수 있습니다.")


if __name__ == "__main__":
    main()
