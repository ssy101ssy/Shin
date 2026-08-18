import logging

from app import config, db, poller
from app.web import create_app

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
log = logging.getLogger("naramarket.run")


def main():
    db.init_db()

    log.info(f"초기 적재 시작 (최근 {config.INITIAL_LOOKBACK_DAYS}일치, 키워드: {config.KEYWORDS})")
    poller.run_once(lookback_days=config.INITIAL_LOOKBACK_DAYS)

    poller.start_scheduler()
    log.info(f"{config.POLL_INTERVAL_MINUTES}분 간격으로 자동 조회를 시작합니다.")

    app = create_app()
    log.info(f"웹 대시보드: http://localhost:{config.WEB_PORT}")
    app.run(host="0.0.0.0", port=config.WEB_PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
