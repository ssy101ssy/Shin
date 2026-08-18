import logging

from apscheduler.schedulers.background import BackgroundScheduler

from . import config, db, g2b_client, notify_email, notify_kakao

log = logging.getLogger("naramarket.poller")


def run_once(lookback_days: int | None = None):
    """모든 (카테고리 x 키워드) 조합을 조회해서 신규 공고를 저장하고 알림을 보낸다."""
    new_count = 0
    for category in config.CATEGORIES:
        for keyword in config.KEYWORDS:
            try:
                for item in g2b_client.search_keyword(category, keyword, lookback_days=lookback_days):
                    is_new = db.insert_bid(item)
                    if is_new:
                        new_count += 1
                        _notify(item)
            except g2b_client.G2BApiError as e:
                log.error(str(e))
            except Exception:
                log.exception(f"[{category}/{keyword}] 조회 중 오류")
    if new_count:
        log.info(f"신규 공고 {new_count}건 저장/알림 완료")
    return new_count


def _notify(bid: dict):
    bid_key = bid["bid_key"]
    try:
        notify_kakao.notify_new_bid(bid)
    except Exception:
        log.exception(f"[{bid_key}] 카카오톡 알림 실패")
    try:
        notify_email.notify_new_bid(bid)
    except Exception:
        log.exception(f"[{bid_key}] 이메일 알림 실패")
    db.mark_notified(bid_key)


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="Asia/Seoul")
    scheduler.add_job(
        run_once,
        "interval",
        minutes=config.POLL_INTERVAL_MINUTES,
        id="poll_g2b",
    )
    scheduler.start()
    return scheduler
