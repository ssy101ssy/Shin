# 나라장터 입찰 모니터

"건설", "앱 개발" 등 키워드가 포함된 나라장터(조달청) 신규 입찰공고를 주기적으로 수집해서
카카오톡(나에게 보내기) + 웹 대시보드로 알려주는 프로그램입니다. 이메일 알림은 코드가 이미
준비되어 있고, 나중에 설정만 켜면 됩니다.

## 1. 사전 준비물 발급받기

### (1) 공공데이터포털 API 키 — 필수
1. https://www.data.go.kr 가입/로그인
2. "조달청_나라장터 입찰공고정보서비스" 검색 → **활용신청** (승인은 보통 자동/즉시)
   https://www.data.go.kr/data/15129394/openapi.do
3. 마이페이지 > 개발계정에서 발급된 **일반 인증키(Encoding)** 복사
4. `.env`의 `G2B_SERVICE_KEY`에 붙여넣기

> API 신청 시 표시되는 오퍼레이션명/파라미터가 이 코드(`app/g2b_client.py`)와 다르면,
> 그 파일의 `OPERATIONS` 딕셔너리와 요청 파라미터만 문서에 맞게 수정하면 됩니다.

### (2) 카카오톡 알림 — 필수
1. https://developers.kakao.com 에서 애플리케이션 생성 → **REST API 키** 복사 → `.env`의 `KAKAO_REST_API_KEY`
2. 내 애플리케이션 > 카카오 로그인: **활성화 ON**
3. 카카오 로그인 > 동의항목: **"카카오톡 메시지 전송"(talk_message)** 을 필수 동의로 설정
4. 카카오 로그인 > Redirect URI: `https://localhost.com` 등록
5. 플랫폼 > Web: 사이트 도메인에 `https://localhost.com` 등록
6. 프로젝트 루트에서 최초 1회 실행:
   ```
   python get_kakao_token.py
   ```
   안내에 따라 브라우저에서 로그인/동의 후, 리다이렉트된 주소창 URL을 붙여넣으면
   `.env`에 `KAKAO_REFRESH_TOKEN`이 자동 저장됩니다. (이후엔 자동 갱신되어 다시 할 필요 없음)

### (3) 이메일 알림 — 나중에 설정 (지금은 건너뛰어도 됨)
`.env`에서 `EMAIL_ENABLED=true`로 바꾸고 `SMTP_USER`, `SMTP_APP_PASSWORD`(Gmail이면 앱 비밀번호),
`EMAIL_TO`를 채우면 자동으로 켜집니다.

## 2. 설치 및 실행

```bash
cd naramarket-monitor
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env   # 위에서 발급받은 키들을 .env에 입력

python run.py
```

- 실행하면 최근 며칠치(`config.yaml`의 `initial_lookback_days`)를 먼저 한 번 수집하고,
  이후 `poll_interval_minutes`(기본 30분)마다 자동으로 새 공고를 확인합니다.
- 새 공고가 뜨면 카카오톡(나에게 보내기)으로 즉시 알림이 오고, DB(`bids.db`)에 쌓입니다.
- 웹 대시보드: http://localhost:5000 (키워드별 필터, 2분마다 자동 새로고침)

## 3. 키워드/설정 변경

`config.yaml`에서 언제든 수정 가능합니다.

```yaml
keywords:
  - "건설"
  - "앱 개발"
categories:
  cnstwk: true   # 공사
  servc: true    # 용역 (SW/앱 개발 관련 공고는 보통 여기)
  thng: false    # 물품
poll_interval_minutes: 30
initial_lookback_days: 3
```

## 4. 항상 켜두려면 (선택)

**Linux/서버 — systemd 예시**
```ini
# /etc/systemd/system/naramarket-monitor.service
[Unit]
Description=Naramarket Bid Monitor

[Service]
WorkingDirectory=/path/to/naramarket-monitor
ExecStart=/path/to/naramarket-monitor/.venv/bin/python run.py
Restart=always

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable --now naramarket-monitor
```

**macOS/Windows** — `run.py`가 스케줄러와 웹서버를 함께 띄우므로, 터미널을 계속 열어두거나
`nohup python run.py &` (macOS) / 작업 스케줄러로 시작 시 자동 실행 등록하면 됩니다.

## 5. 구조

```
naramarket-monitor/
  run.py                  # 진입점: 초기 수집 -> 스케줄러 -> 웹서버
  get_kakao_token.py       # 카카오 최초 인증(1회)
  config.yaml              # 키워드/주기 등 설정
  .env                      # 키/비밀값 (git에 커밋 금지)
  app/
    config.py               # 설정 로딩
    g2b_client.py            # 나라장터 OpenAPI 클라이언트
    db.py                    # SQLite 저장/조회
    poller.py                # 주기적 수집 + 알림 트리거
    notify_kakao.py          # 카카오톡 나에게 보내기
    notify_email.py          # 이메일 (기본 비활성)
    web.py, templates/       # Flask 대시보드
```
