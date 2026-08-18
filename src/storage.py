"""신규 공고 중복 알림 방지(SQLite) + 전체 수집 이력 저장(CSV)."""
from __future__ import annotations

import csv
import sqlite3
from contextlib import closing

from . import config

CSV_FIELDS = [
    "_category",
    "_matched_keyword",
    "bidNtceNo",
    "bidNtceOrd",
    "bidNtceNm",
    "ntceInsttNm",
    "dminsttNm",
    "bidNtceDt",
    "bidClseDt",
    "opengDt",
    "presmptPrce",
    "bidMethdNm",
    "ntceInsttOfclNm",
    "ntceInsttOfclTelNo",
]


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS seen_bids (
            category TEXT NOT NULL,
            bid_ntce_no TEXT NOT NULL,
            bid_ntce_ord TEXT NOT NULL,
            keyword TEXT,
            bid_ntce_nm TEXT,
            first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (category, bid_ntce_no, bid_ntce_ord)
        )
        """
    )
    return conn


def filter_new(items: list[dict]) -> list[dict]:
    """이전에 알림을 보낸 적 없는(=처음 발견된) 공고만 반환."""
    new_items = []
    with closing(_connect()) as conn:
        for item in items:
            key = (
                item.get("_category", ""),
                str(item.get("bidNtceNo", "")),
                str(item.get("bidNtceOrd", "")),
            )
            row = conn.execute(
                "SELECT 1 FROM seen_bids WHERE category=? AND bid_ntce_no=? "
                "AND bid_ntce_ord=?",
                key,
            ).fetchone()
            if row is None:
                new_items.append(item)
    return new_items


def mark_seen(items: list[dict]) -> None:
    with closing(_connect()) as conn:
        for item in items:
            conn.execute(
                """
                INSERT OR IGNORE INTO seen_bids
                    (category, bid_ntce_no, bid_ntce_ord, keyword, bid_ntce_nm)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    item.get("_category", ""),
                    str(item.get("bidNtceNo", "")),
                    str(item.get("bidNtceOrd", "")),
                    item.get("_matched_keyword", ""),
                    item.get("bidNtceNm", ""),
                ),
            )
        conn.commit()


def append_csv(items: list[dict]) -> None:
    """조회된 전체 공고를 누적 저장 (알림 대상 여부와 무관하게 모두 기록)."""
    if not items:
        return
    is_new_file = not config.CSV_PATH.exists()
    with open(config.CSV_PATH, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        if is_new_file:
            writer.writeheader()
        for item in items:
            writer.writerow(item)
