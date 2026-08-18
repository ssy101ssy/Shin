"""
공공데이터포털 "조달청_나라장터 입찰공고정보서비스" (BidPublicInfoService04) 클라이언트.

서비스 신청 페이지: https://www.data.go.kr/data/15129394/openapi.do
검색조건(공고명 키워드) 오퍼레이션을 사용합니다:
  - 공사: getBidPblancListInfoCnstwkPPSSrch
  - 용역: getBidPblancListInfoServcPPSSrch
  - 물품: getBidPblancListInfoThngPPSSrch

주의: 공공데이터포털 API는 활용신청 승인 후에도 오퍼레이션명이나 응답 필드가
      기관 사정으로 조금씩 달라질 수 있습니다. 실제 신청한 API 문서의
      "상세설명/미리보기" 탭과 아래 OPERATIONS, FIELD 매핑을 대조해서
      다르면 이 파일만 수정하면 됩니다.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

import requests

from . import config

BASE_URL = "http://apis.data.go.kr/1230000/BidPublicInfoService04"

OPERATIONS = {
    "cnstwk": "getBidPblancListInfoCnstwkPPSSrch",
    "servc": "getBidPblancListInfoServcPPSSrch",
    "thng": "getBidPblancListInfoThngPPSSrch",
}


class G2BApiError(Exception):
    pass


def _extract_xml_error(text: str) -> str | None:
    """data.go.kr는 키 오류 등에서 type=json이어도 XML 에러를 돌려주는 경우가 있다."""
    if not text.lstrip().startswith("<"):
        return None
    msg = re.search(r"<returnAuthMsg>(.*?)</returnAuthMsg>", text)
    reason = re.search(r"<returnReasonCode>(.*?)</returnReasonCode>", text)
    if msg:
        return f"{msg.group(1)} (code={reason.group(1) if reason else '?'})"
    return text[:300]


def _fmt_dt(dt: datetime) -> str:
    return dt.strftime("%Y%m%d%H%M")


def fetch_page(category: str, keyword: str, page_no: int, bgn_dt: datetime, end_dt: datetime):
    if category not in OPERATIONS:
        raise ValueError(f"unknown category: {category}")
    if not config.G2B_SERVICE_KEY:
        raise G2BApiError("G2B_SERVICE_KEY가 설정되지 않았습니다. .env를 확인하세요.")

    url = f"{BASE_URL}/{OPERATIONS[category]}"
    params = {
        "serviceKey": config.G2B_SERVICE_KEY,
        "pageNo": page_no,
        "numOfRows": config.NUM_OF_ROWS,
        "inqryDiv": 1,  # 1 = 공고게시일시 기준 조회
        "inqryBgnDt": _fmt_dt(bgn_dt),
        "inqryEndDt": _fmt_dt(end_dt),
        "bidNtceNm": keyword,
        "type": "json",
    }
    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()

    err = _extract_xml_error(resp.text)
    if err:
        raise G2BApiError(f"[{category}/{keyword}] API 오류: {err}")

    data = resp.json()
    body = data.get("response", {}).get("body", {})
    header = data.get("response", {}).get("header", {})
    result_code = header.get("resultCode")
    if result_code not in (None, "00", 0):
        raise G2BApiError(
            f"[{category}/{keyword}] API 오류: {header.get('resultMsg', result_code)}"
        )

    items = body.get("items") or []
    if isinstance(items, dict):
        # 결과가 1건일 때 dict로 오는 경우 방어
        items = items.get("item", [])
        if isinstance(items, dict):
            items = [items]
    total_count = int(body.get("totalCount", 0))
    return items, total_count


def search_keyword(category: str, keyword: str, lookback_days: int | None = None):
    """키워드 하나에 대해 지정 기간 내 전체 페이지를 순회하며 결과를 yield."""
    end_dt = datetime.now()
    days = lookback_days if lookback_days is not None else max(1, config.POLL_INTERVAL_MINUTES // (60 * 24) + 1)
    bgn_dt = end_dt - timedelta(days=days)

    page_no = 1
    while True:
        items, total_count = fetch_page(category, keyword, page_no, bgn_dt, end_dt)
        if not items:
            break
        for raw in items:
            yield normalize_item(raw, category, keyword)
        if page_no * config.NUM_OF_ROWS >= total_count:
            break
        page_no += 1


def normalize_item(raw: dict, category: str, keyword: str) -> dict:
    bid_ntce_no = raw.get("bidNtceNo", "")
    bid_ntce_ord = raw.get("bidNtceOrd", "")
    bid_key = f"{category}:{bid_ntce_no}-{bid_ntce_ord}"
    detail_url = (
        f"https://www.g2b.go.kr/ep/invitation/publish/bidInfoDtl.do"
        f"?bidno={bid_ntce_no}&bidseq={bid_ntce_ord}"
        if bid_ntce_no
        else ""
    )
    return {
        "bid_key": bid_key,
        "bid_ntce_no": bid_ntce_no,
        "bid_ntce_nm": raw.get("bidNtceNm", ""),
        "ntce_instt_nm": raw.get("ntceInsttNm", ""),
        "dminstt_nm": raw.get("dminsttNm", ""),
        "category": category,
        "keyword": keyword,
        "bid_ntce_dt": raw.get("bidNtceDt", ""),
        "bid_clse_dt": raw.get("bidClseDt", ""),
        "detail_url": detail_url,
        "raw": raw,
    }
