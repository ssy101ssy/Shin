"""환경설정 로드: .env, 키워드 목록, 경로."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

G2B_SERVICE_KEY = os.getenv("G2B_SERVICE_KEY", "").strip()
KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY", "").strip()
KAKAO_REDIRECT_URI = os.getenv("KAKAO_REDIRECT_URI", "").strip()

DATA_DIR = BASE_DIR / "data"
TOKEN_DIR = BASE_DIR / "tokens"
KEYWORDS_FILE = BASE_DIR / "config" / "keywords.txt"
DB_PATH = DATA_DIR / "bids.db"
CSV_PATH = DATA_DIR / "collected_bids.csv"
KAKAO_TOKEN_PATH = TOKEN_DIR / "kakao_token.json"

DATA_DIR.mkdir(exist_ok=True)
TOKEN_DIR.mkdir(exist_ok=True)


def load_keywords() -> list[str]:
    if not KEYWORDS_FILE.exists():
        return []
    keywords = []
    for line in KEYWORDS_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        keywords.append(line)
    return keywords


def require_g2b_key() -> None:
    if not G2B_SERVICE_KEY:
        raise SystemExit(
            "G2B_SERVICE_KEY가 설정되지 않았습니다. .env 파일에 공공데이터포털 "
            "서비스키(Decoding 값)를 입력하세요."
        )
