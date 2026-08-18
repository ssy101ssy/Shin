# 나라장터 입찰공고 키워드 감시 자동화

조달청 나라장터(G2B) Open API로 지정한 키워드가 포함된 입찰공고를 주기적으로
조회하여, 신규 공고가 뜨면 카카오톡 "나에게 보내기"로 알려주고, 조회된 모든
공고는 CSV로 계속 누적 수집합니다.

- 신규 공고 감지 → 카카오톡 알림
- 조회된 전체 공고 → `data/collected_bids.csv` 에 누적 저장 (전체 데이터 수집)
- 중복 알림 방지용 이력은 `data/bids.db`(SQLite)에 저장

## 1. 준비물

1. **공공데이터포털(data.go.kr) 서비스키**
   - [나라장터 입찰공고정보서비스](https://www.data.go.kr/data/15129394/openapi.do)
     활용신청 후 발급받은 서비스키의 **Decoding(디코딩) 값**을 사용합니다.
2. **카카오 디벨로퍼스 앱** (카카오톡 "나에게 보내기"용)
   1. https://developers.kakao.com 에서 애플리케이션 생성
   2. [내 애플리케이션 > 앱 설정 > 카카오 로그인] 활성화
   3. [카카오 로그인 > Redirect URI] 에 임의의 URL(예: `https://example.com/oauth`) 등록
      → `.env`의 `KAKAO_REDIRECT_URI`와 동일해야 함
   4. [카카오 로그인 > 동의항목]에서 **카카오톡 메시지 전송(talk_message)** 항목 활성화
   5. 앱이 아직 검수 전(개발 단계)이라면 [앱 설정 > 팀원 관리]에 본인 카카오계정을
      컨슈머(테스터)로 등록해야 알림이 정상 동작합니다.
   6. [앱 설정 > 앱 키]에서 **REST API 키** 확인

## 2. 설치

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
```

`.env` 파일을 열어 아래 값을 입력하세요.

```env
G2B_SERVICE_KEY=발급받은_서비스키_Decoding값
KAKAO_REST_API_KEY=카카오_앱_REST_API_키
KAKAO_REDIRECT_URI=https://example.com/oauth
```

## 3. 감시 키워드 설정

`config/keywords.txt` 를 열어 한 줄에 하나씩 키워드를 입력하세요.
입찰공고명(제목)에 해당 단어가 포함된 공고만 대상이 됩니다.

```
소프트웨어 개발
AI 솔루션
시스템 유지보수
```

## 4. 카카오톡 알림 최초 1회 인증

```bash
python -m src.kakao_auth
```

안내되는 URL을 브라우저에서 열어 카카오 로그인 후 리디렉션된 주소를
복사해 붙여넣으면 `tokens/kakao_token.json` 에 인증 토큰이 저장됩니다.
(이후에는 토큰이 자동으로 갱신되므로 다시 실행할 필요 없습니다. 단, 카카오
정책상 refresh token이 만료되면 재인증이 필요할 수 있습니다.)

## 5. 실행

```bash
# 최근 1일치 조회, 신규 공고 있으면 카카오톡 알림 + CSV 저장
python -m src.main

# 최근 3일치 조회
python -m src.main --days 3

# 카카오톡 알림 없이 수집만 (CSV/DB 저장은 항상 수행됨)
python -m src.main --no-notify

# 30분 간격으로 계속 반복 실행 (터미널을 켜둔 채로 감시, Ctrl+C로 종료)
python -m src.main --watch 30
```

전체 수집 데이터는 `data/collected_bids.csv` 를 엑셀로 열어 확인할 수 있습니다.

## 6. PC에서 자동 스케줄로 실행하기

터미널을 계속 켜둘 필요 없이 OS 스케줄러로 주기 실행할 수도 있습니다.

### macOS / Linux (cron)

```bash
crontab -e
```

```
*/30 * * * * cd /path/to/Shin && /path/to/.venv/bin/python -m src.main >> logs.txt 2>&1
```

### Windows (작업 스케줄러)

1. `작업 스케줄러` 실행 → `작업 만들기`
2. 트리거: "30분마다 반복" 등 원하는 주기로 설정
3. 동작: 프로그램/스크립트에 `C:\path\to\.venv\Scripts\python.exe`,
   인수에 `-m src.main`, 시작 위치에 프로젝트 폴더 경로 입력

## 7. 문제 해결

- **API 오류(resultCode)가 뜨는 경우**: 서비스키가 잘못됐거나(Encoding 값을 넣은 경우),
  활용신청이 아직 승인 대기 중일 수 있습니다. data.go.kr 마이페이지에서
  승인 상태를 확인하세요.
- **카카오톡 메시지가 안 오는 경우**: `talk_message` 동의항목 활성화 여부,
  테스터 등록 여부를 확인하고 `python -m src.kakao_auth` 를 다시 실행해보세요.
- 응답 필드명이 실제 API 문서와 다르게 오는 경우 `src/storage.py`의
  `CSV_FIELDS`, `src/main.py`의 메시지 포맷 부분을 실제 응답에 맞게 조정하세요.

## 보안 참고

- `.env`, `tokens/`, `data/` 는 `.gitignore`에 포함되어 있어 git에 커밋되지 않습니다.
  서비스키나 카카오 토큰을 절대 커밋/공유하지 마세요.
