import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
    _yaml = yaml.safe_load(f)

KEYWORDS = _yaml.get("keywords", [])
CATEGORIES = {k: v for k, v in _yaml.get("categories", {}).items() if v}
POLL_INTERVAL_MINUTES = int(_yaml.get("poll_interval_minutes", 30))
INITIAL_LOOKBACK_DAYS = int(_yaml.get("initial_lookback_days", 3))
NUM_OF_ROWS = int(_yaml.get("num_of_rows", 100))

G2B_SERVICE_KEY = os.getenv("G2B_SERVICE_KEY", "")

KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY", "")
KAKAO_REFRESH_TOKEN = os.getenv("KAKAO_REFRESH_TOKEN", "")

EMAIL_ENABLED = os.getenv("EMAIL_ENABLED", "false").lower() == "true"
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")

WEB_PORT = int(os.getenv("WEB_PORT", "5000"))

DB_PATH = BASE_DIR / "bids.db"
ENV_PATH = BASE_DIR / ".env"
