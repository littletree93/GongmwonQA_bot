# GongmwonQA_bot Make 시나리오 리뷰

현재 blueprint: 3모듈 직선 구조

```
Custom Webhook (1) → OpenAI Chat (3) → Telegram SendReply (6)
```

Telegram → Make Custom Webhook URL 연동 방식은 **Watch Updates 대신 Webhook** 이라도 동작합니다.

---

## 잘 된 점

- 끝까지 연결된 **최소 E2E** (메시지 수신 → AI → 회신)
- OpenAI 연결(`GongmwonQA_bot`)·Telegram 연결 분리
- 사용자 텍스트 `{{1.message.text}}` 로 webhook 페이로드 가정 (Telegram Update 형식)

---

## 반드시 수정할 버그 (지금 상태면 회신 실패 가능)

### 1. Telegram `chatId` 매핑 오류

| 현재 | 수정 |
|------|------|
| `{{3.id}}` | `{{1.message.chat.id}}` |

모듈 3은 OpenAI 응답이라 **채팅 ID가 없습니다**. Webhook(1)의 Telegram update에서 가져와야 합니다.

### 2. Telegram `text` 매핑

| 현재 | 수정 (Make 출력 필드명에 맞게 선택) |
|------|--------------------------------------|
| `{{3.result}}` | `{{3.choices[1].message.content}}` 또는 모듈 출력 패널의 **Content** 필드 |

`result`만 쓰면 빈 메시지가 갈 수 있습니다. 시나리오 실행 로그에서 모듈 3 출력 키를 한 번 확인하세요.

### 3. `replyToMessageId` (권장)

답장 스레드 유지:

```
{{1.message.message_id}}
```

---

## 설계상 다음에 넣을 것 (계획 대비)

현재는 **법령 API·조문 인용·프로필 온보딩이 없는 일반 GPT 봇**입니다. 계획의 “조문 인용 답변”을 하려면 아래 중 하나를 선택하세요.

### A안 — Webhook 백엔드 (권장, 모듈 수 적음)

```
Webhook(1) → HTTP POST /ask (우리 webhook_app) → Telegram Send
```

- Body: `{"chat_id":"{{1.message.chat.id}}","question":"{{1.message.text}}"}`
- Header: `X-Webhook-Secret: ...`
- 응답 `text`를 Telegram에 전달

로컬/VPS: `uvicorn webhook_app:app --port 8765` + ngrok 등

### B안 — Make 안에서 확장

1. **Router**: `/start`, `/settings` → 온보딩(Data Store)
2. **OpenAI 1차**: JSON 분류 (`intent`, `keyword`, `subtopic`) — [`prompts/classify_prompt.txt`](../prompts/classify_prompt.txt)
3. **Iterator**: `law_vcodes[]` — [`config/applied_services.json`](../config/applied_services.json) 분류코드
4. **HTTP**: `lawSearch.do?target=couseLs&vcode=L0000000010015&lj=jo&query=...`
5. **OpenAI 2차**: 조문 + 질문 → 인용 답변 — [`prompts/answer_prompt.txt`](../prompts/answer_prompt.txt)
6. **Telegram Send**

분류코드 예: 복무윤리 `L0000000010015`, 예규 `A0000000010019`

---

## OpenAI 모듈 설정 권장값

| 항목 | 현재 | 권장 |
|------|------|------|
| Model | gpt-5-mini | 유지 가능 (비용·속도) |
| Temperature | 1 | **0 ~ 0.2** (법령 답변은 낮게) |
| System 메시지 | 없음 | 공무원 인사·복무·징계, **제공 조문만 인용**, 법률자문 아님 |
| Response format | text | 2단계 구성 시 **json_object** (분류/답변 단계) |

System 예시 (1차 없이 단일 GPT만 쓸 때 최소):

```
당신은 국가공무원 인사·복무·징계 법령 안내 봇입니다.
확실하지 않으면 "법령 전문 확인이 필요합니다"라고 하고
https://www.law.go.kr 링크를 안내하세요. 법률 자문이 아닙니다.
```

---

## Webhook 트리거 점검

- Telegram `setWebhook` URL = Make 시나리오 Custom Webhook URL
- Make 시나리오 **ON**
- 테스트: `/start` 말고 일반 질문 한 줄 → 실행 로그에 bundle 1개 생성되는지

---

## 신청하신 맞춤형 분류와 HTTP 예시

**김영란법(청탁금지)** 질의 → vcode `L0000000010015` (국가공무원 복무윤리)

```
http://www.law.go.kr/DRF/lawSearch.do?OC={LAW_OC}&target=couseLs&type=JSON&vcode=L0000000010015&lj=jo&query={키워드}&display=10&page=1
```

**예규** → `target=admrul&vcode=A0000000010019`

Header: `User-Agent` 브라우저 문자열 필수 ([`code/law_client.py`](../code/law_client.py) 참고)

---

## 권장 작업 순서

1. chatId / text 매핑 수정 → **봇이 답장 오는지** 확인  
2. System prompt + temperature 0.2  
3. HTTP `POST /ask` 한 단계 추가 (A안) 또는 법령 HTTP + 2차 OpenAI (B안)  
4. `/start` 온보딩 Data Store ([`Bot_Onboarding.blueprint.md`](Bot_Onboarding.blueprint.md))
