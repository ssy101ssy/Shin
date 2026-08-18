"""조달청 나라장터 입찰공고정보서비스(BidPublicInfoService) 클라이언트.

data.go.kr: https://www.data.go.kr/data/15129394/openapi.do
"나라장터 검색조건에 의한 입찰공고 목록" 오퍼레이션(PPSSrch)을 사용해
업무구분(물품/용역/공사/외자)별로 입찰공고명(bidNtceNm)에 특정 키워드가
포함된 공고를 조회한다.
"""
from __future__ import annotations

import requests

from . import config

BASE_URL = "http://apis.data.go.kr/1230000/BidPublicInfoService"

# 업무구분별 "나라장터 검색조건" 키워드 검색 오퍼레이션
OPERATIONS = {
    "물품": "getBidPblancListInfoThngPPSSrch",
    "용역": "getBidPblancListInfoServcPPSSrch",
    "공사": "getBidPblancListInfoCnstwkPPSSrch",
    "외자": "getBidPblancListInfoFrgcptPPSSrch",
}


class G2BApiError(RuntimeError):
    pass


def _request(operation: str, params: dict) -> dict:
    config.require_g2b_key()
    url = f"{BASE_URL}/{operation}"
    query = {
        "serviceKey": config.G2B_SERVICE_KEY,
        "type": "json",
        **params,
    }
    resp = requests.get(url, params=query, timeout=20)
    resp.raise_for_status()

    try:
        payload = resp.json()
    except ValueError as exc:
        raise G2BApiError(
            f"[{operation}] JSON 파싱 실패 (서비스키 오류 등으로 XML/오류 메시지가 "
            f"반환됐을 수 있습니다): {resp.text[:500]}"
        ) from exc

    header = payload.get("response", {}).get("header", {})
    result_code = header.get("resultCode")
    if result_code not in ("00", "0", None):
        raise G2BApiError(
            f"[{operation}] API 오류 resultCode={result_code} "
            f"resultMsg={header.get('resultMsg')}"
        )
    return payload


def search_keyword(
    category: str,
    keyword: str,
    begin_dt: str,
    end_dt: str,
    num_of_rows: int = 100,
    max_pages: int = 10,
) -> list[dict]:
    """카테고리(물품/용역/공사/외자)별 입찰공고명 키워드 검색.

    begin_dt / end_dt: 'YYYYMMDDHHMM' 형식 (공고게시일시 기준 범위).
    """
    if category not in OPERATIONS:
        raise ValueError(f"알 수 없는 카테고리: {category}")

    operation = OPERATIONS[category]
    items: list[dict] = []
    page = 1
    total_count = None

    while page <= max_pages:
        payload = _request(
            operation,
            {
                "pageNo": page,
                "numOfRows": num_of_rows,
                "inqryDiv": 1,  # 1=공고게시일시로 조회
                "inqryBgnDt": begin_dt,
                "inqryEndDt": end_dt,
                "bidNtceNm": keyword,
            },
        )
        body = payload.get("response", {}).get("body", {})
        if total_count is None:
            total_count = int(body.get("totalCount", 0) or 0)

        page_items = body.get("items") or []
        # data.go.kr 계열 API는 결과가 1건일 때 list가 아닌 dict로 오는 경우가 있음
        if isinstance(page_items, dict):
            page_items = [page_items]
        items.extend(page_items)

        if not page_items or len(items) >= total_count:
            break
        page += 1

    for item in items:
        item["_category"] = category
        item["_matched_keyword"] = keyword

    return items
