# Make 시나리오: Law_Sync

스케줄: **Every day 03:00** (Asia/Seoul).

## Option A — Webhook (권장)

### 1. Schedule

Cron: `0 3 * * *`

### 2. HTTP > Make a request

- Method: `POST`
- URL: `{{WEBHOOK_BASE}}/sync`
- Header: `X-Webhook-Secret: {{WEBHOOK_SECRET}}`

### 3. (선택) Email / Telegram 관리자 알림

Body: `{{2.data.log}}`

로컬에서 동일 작업:

```bash
cd code
python sync_cache.py --pages 2
```

## Option B — Make만 사용

1. Data store `articles_cache` (또는 Google Sheets) 생성  
2. Iterator: MVP vcode 5개 × SYNC_QUERIES 10개  
3. HTTP `lawSearch.do?target=couseLs&vcode=...&lj=jo&query=...`  
4. Parse JSON → Add/replace bulk records  
5. 키: `vcode|법령명|조문번호`

캐시 키워드 목록 (`sync_cache.py`와 동일):

- 임용, 승진, 휴가, 연가, 징계, 소청, 보수, 겸직, 출장, 고충

## Bot_Main 연동

`/ask` 처리 시:

1. Data store / JSON cache에서 keyword 검색  
2. hit 있으면 lawService 본문만 호출  
3. miss면 맞춤형 API 실시간 호출

Python webhook은 `LawClient.search_cache()`가 이 역할을 수행합니다.
