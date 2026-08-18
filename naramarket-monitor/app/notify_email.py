"""이메일 알림. 지금은 비활성화 상태이며, 나중에 .env에서
EMAIL_ENABLED=true 로 바꾸고 SMTP 정보를 채우면 바로 동작합니다."""
from __future__ import annotations

import smtplib
from email.mime.text import MIMEText

from . import config


def is_enabled() -> bool:
    return bool(config.EMAIL_ENABLED and config.SMTP_USER and config.SMTP_APP_PASSWORD and config.EMAIL_TO)


def notify_new_bid(bid: dict):
    if not is_enabled():
        return

    subject = f"[나라장터] 새 입찰공고: {bid['bid_ntce_nm'][:50]}"
    body = (
        f"키워드: {bid['keyword']}\n"
        f"공고명: {bid['bid_ntce_nm']}\n"
        f"공고기관: {bid.get('ntce_instt_nm') or '-'}\n"
        f"수요기관: {bid.get('dminstt_nm') or '-'}\n"
        f"공고일시: {bid.get('bid_ntce_dt') or '-'}\n"
        f"마감일시: {bid.get('bid_clse_dt') or '-'}\n"
        f"상세: {bid.get('detail_url') or '-'}\n"
    )
    msg = MIMEText(body, _charset="utf-8")
    msg["Subject"] = subject
    msg["From"] = config.SMTP_USER
    msg["To"] = config.EMAIL_TO

    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
        server.starttls()
        server.login(config.SMTP_USER, config.SMTP_APP_PASSWORD)
        server.sendmail(config.SMTP_USER, [config.EMAIL_TO], msg.as_string())
