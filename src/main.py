"""나라장터 입찰공고 키워드 감시 및 카카오톡 알림 프로그램.

실행 예:
    python -m src.main                # 최근 1일치 조회, 신규 공고 있으면 카카오톡 알림
    python -m src.main --days 3       # 최근 3일치 조회
    python -m src.main --no-notify    # 카카오톡 알림 없이 수집만 (전체 데이터는 CSV/DB에 계속 누적)
    python -m src.main --watch 30     # 30분 간격으로 계속 반복 실행 (Ctrl+C로 종료)
"""
from __future__ import annotations

import argparse
import time
from datetime import datetime, timedelta

from . import config, g2b_client, kakao_notify, storage

CATEGORIES = list(g2b_client.OPERATIONS.keys())
MAX_ITEMS_IN_MESSAGE = 10


def _date_range(days: int) -> tuple[str, str]:
    end = datetime.now()
    begin = end - timedelta(days=days)
    return begin.strftime("%Y%m%d0000"), end.strftime("%Y%m%d2359")


def collect(days: int) -> tuple[list[dict], list[dict]]:
    """키워드별/업무구분별로 조회하여 (전체 수집 결과, 신규 항목)을 반환."""
    keywords = config.load_keywords()
    if not keywords:
        print("config/keywords.txt 에 감시할 키워드를 먼저 입력하세요.")
        return [], []

    begin_dt, end_dt = _date_range(days)
    all_items: list[dict] = []

    for keyword in keywords:
        for category in CATEGORIES:
            try:
                items = g2b_client.search_keyword(category, keyword, begin_dt, end_dt)
            except g2b_client.G2BApiError as exc:
                print(f"[경고] {category}/{keyword} 조회 실패: {exc}")
                continue
            print(f"- [{category}] '{keyword}' 검색결과 {len(items)}건")
            all_items.extend(items)
            time.sleep(0.2)  # API 과다호출 방지

    new_items = storage.filter_new(all_items)
    return all_items, new_items


def notify(new_items: list[dict]) -> None:
    if not new_items:
        return

    lines = [f"나라장터 신규 입찰공고 {len(new_items)}건"]
    for item in new_items[:MAX_ITEMS_IN_MESSAGE]:
        lines.append(
            f"\n[{item.get('_category')}] {item.get('bidNtceNm', '(제목없음)')}"
            f"\n기관: {item.get('ntceInsttNm', '-')}"
            f"\n마감: {item.get('bidClseDt', '-')}"
            f"\n공고번호: {item.get('bidNtceNo', '-')}-{item.get('bidNtceOrd', '-')}"
        )
    remaining = len(new_items) - MAX_ITEMS_IN_MESSAGE
    if remaining > 0:
        lines.append(f"\n...외 {remaining}건 더 (data/collected_bids.csv 확인)")

    text = "\n".join(lines)
    kakao_notify.send_text(text, web_url="https://www.g2b.go.kr")
    print("카카오톡 알림 발송 완료")


def run_once(days: int, notify_enabled: bool) -> None:
    all_items, new_items = collect(days)
    storage.append_csv(all_items)
    print(f"\n총 수집 {len(all_items)}건 / 신규 {len(new_items)}건")

    for item in new_items:
        print(f"  [NEW][{item['_category']}] {item.get('bidNtceNm')}")

    if notify_enabled and new_items:
        try:
            notify(new_items)
        except Exception as exc:
            print(f"[경고] 카카오톡 알림 발송 실패: {exc}")

    storage.mark_seen(new_items)


def main() -> None:
    parser = argparse.ArgumentParser(description="나라장터 입찰공고 키워드 감시")
    parser.add_argument(
        "--days", type=int, default=1, help="최근 며칠간의 공고를 조회할지 (기본 1일)"
    )
    parser.add_argument(
        "--no-notify",
        action="store_true",
        help="카카오톡 알림을 보내지 않고 수집만 진행 (CSV/DB 저장은 항상 수행)",
    )
    parser.add_argument(
        "--watch",
        type=int,
        default=0,
        help="지정한 분(minute) 간격으로 반복 실행 (0이면 1회만 실행 후 종료)",
    )
    args = parser.parse_args()

    if args.watch <= 0:
        run_once(args.days, notify_enabled=not args.no_notify)
        return

    print(f"{args.watch}분 간격으로 감시를 시작합니다. (Ctrl+C로 종료)")
    while True:
        print(f"\n===== {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} 실행 =====")
        try:
            run_once(args.days, notify_enabled=not args.no_notify)
        except Exception as exc:
            print(f"[오류] 실행 중 예외 발생: {exc}")
        time.sleep(args.watch * 60)


if __name__ == "__main__":
    main()
