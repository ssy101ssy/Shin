import json
import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS bids (
    bid_key TEXT PRIMARY KEY,       -- bidNtceNo + bidNtceOrd 조합, 공고 고유키
    bid_ntce_no TEXT,
    bid_ntce_nm TEXT,
    ntce_instt_nm TEXT,             -- 공고기관
    dminstt_nm TEXT,                -- 수요기관
    category TEXT,                  -- cnstwk / servc / thng
    keyword TEXT,                   -- 어떤 키워드로 매칭됐는지
    bid_ntce_dt TEXT,                -- 공고게시일시
    bid_clse_dt TEXT,                -- 입찰마감일시
    detail_url TEXT,
    raw_json TEXT,
    notified INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_bids_created_at ON bids(created_at);
CREATE INDEX IF NOT EXISTS idx_bids_keyword ON bids(keyword);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def bid_exists(bid_key: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT 1 FROM bids WHERE bid_key = ?", (bid_key,)).fetchone()
        return row is not None


def insert_bid(item: dict) -> bool:
    """새 공고면 True를 반환하고 저장, 이미 있으면 False."""
    if bid_exists(item["bid_key"]):
        return False
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO bids (
                bid_key, bid_ntce_no, bid_ntce_nm, ntce_instt_nm, dminstt_nm,
                category, keyword, bid_ntce_dt, bid_clse_dt, detail_url, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["bid_key"],
                item.get("bid_ntce_no"),
                item.get("bid_ntce_nm"),
                item.get("ntce_instt_nm"),
                item.get("dminstt_nm"),
                item.get("category"),
                item.get("keyword"),
                item.get("bid_ntce_dt"),
                item.get("bid_clse_dt"),
                item.get("detail_url"),
                json.dumps(item.get("raw", {}), ensure_ascii=False),
            ),
        )
    return True


def mark_notified(bid_key: str):
    with get_conn() as conn:
        conn.execute("UPDATE bids SET notified = 1 WHERE bid_key = ?", (bid_key,))


def list_bids(keyword: str | None = None, limit: int = 200):
    with get_conn() as conn:
        if keyword:
            rows = conn.execute(
                "SELECT * FROM bids WHERE keyword = ? ORDER BY created_at DESC LIMIT ?",
                (keyword, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM bids ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]


def count_bids():
    with get_conn() as conn:
        return conn.execute("SELECT COUNT(*) c FROM bids").fetchone()["c"]
