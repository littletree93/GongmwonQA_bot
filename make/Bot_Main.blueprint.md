# Make 시나리오: Bot_Main

텔레그램 질문 → (프로필 조회) → Webhook `/ask` → 답변 전송.

> **권장**: 법령 API·OpenAI 2단계 호출은 Python webhook([`../code/webhook_app.py`](../code/webhook_app.py))에 위임하고, Make는 Telegram I/O만 담당하면 오퍼레이션·IP 문제가 줄어듭니다.

## Variables

| 이름 | 설명 |
|------|------|
| `WEBHOOK_BASE` | FastAPI 서버 URL |
| `WEBHOOK_SECRET` | 인증 헤더 |
| `TELEGRAM_BOT_TOKEN` | 봇 토큰 |

## 모듈 순서

### 1. Telegram Bot > Watch Updates

Instant trigger.

### 2. Filter

- `message.text` exists
- `message.from.is_bot` = false
- `message.text` does not match `^/(start|settings)$` → 온보딩 시나리오로 분기 시 **제외**

### 3. Router — 명령어

| 조건 | 동작 |
|------|------|
| text = `/start` or `/settings` | **Run a scenario** → Bot_Onboarding |
| else | 본 처리 |

### 4. Data store > Get a record (선택)

Key: `{{1.message.chat.id}}`

webhook 사용 시 **생략** 가능 (프로필은 서버 JSON에 저장).

### 5. HTTP > Make a request — 질문 처리

- URL: `POST {{WEBHOOK_BASE}}/ask`
- Headers: `X-Webhook-Secret: {{WEBHOOK_SECRET}}`
- Body:

```json
{
  "chat_id": "{{1.message.chat.id}}",
  "question": "{{1.message.text}}"
}
```

### 6. Router — 응답 타입

`{{5.data.type}}` 기준:

| type | 동작 |
|------|------|
| `onboarding` | Send message + inline keyboard (`{{5.data.keyboard}}`) |
| `answer` / `text` / `prec` | Send message `{{5.data.text}}` |
| `error` | Send message 오류 안내 |

### 7. Telegram > Send a message

- Chat ID: `{{1.message.chat.id}}`
- Text: `{{5.data.text}}`
- Parse mode: Markdown (링크 포함 시)

---

## Make-only 구현 (webhook 없이)

OpenAI·법령 API를 Make에서 직접 호출할 때의 모듈 체인.

### A. OpenAI — 1차 분류

Model: `gpt-4o-mini`, Response format: JSON  
System: [`../prompts/classify_prompt.txt`](../prompts/classify_prompt.txt)  
User: `질문: {{text}}` + Data store 프로필 요약

### B. HTTP — 맞춤형 조문 검색

URL (직접 조립, params 사용 금지):

```
http://www.law.go.kr/DRF/lawSearch.do?OC={{LAW_OC}}&target=couseLs&type=JSON&vcode={{vcode}}&lj=jo&query={{encodeURL(keyword)}}&display=20&page=1
```

Headers:

```
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 ...
```

Iterator: `{{profile.law_vcodes[]}}` 각 vcode마다 호출 → Array aggregator로 조문 병합.

subtopic 매핑 (Set variable):

| subtopic | vcode 우선 |
|----------|------------|
| 징계 | vcode_징계_소청_국가, vcode_예규_인사혁신 |
| 휴가 | vcode_복무_국가, vcode_예규_인사혁신 |

### C. HTTP — 법령 본문 (선택)

```
http://www.law.go.kr/DRF/lawService.do?OC={{LAW_OC}}&target=law&type=JSON&ID={{법령ID}}
```

### D. OpenAI — 2차 답변

System: [`../prompts/answer_prompt.txt`](../prompts/answer_prompt.txt)  
User: `[제공 조문]` + 질문  
Output JSON: `answer`, `citations[]`

### E. Telegram Send

본문 + 참조 링크 + 면책 문구.

---

## 오류 처리

HTTP status ≠ 200 → Send message:

```
법령 API 또는 서버에 일시적인 오류가 있습니다. 잠시 후 다시 시도해 주세요.
```
