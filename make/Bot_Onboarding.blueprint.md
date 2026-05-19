# Make 시나리오: Bot_Onboarding

트리거: **Telegram Bot > Watch Updates** (Bot_Main과 동일 봇, 별 시나리오)  
또는 Bot_Main에서 **Run a scenario**로 호출.

## Variables (시나리오 변수)

| 이름 | 예시 |
|------|------|
| `WEBHOOK_BASE` | `https://your-vps:8765` |
| `WEBHOOK_SECRET` | `.env`의 WEBHOOK_SECRET |
| `TELEGRAM_BOT_TOKEN` | BotFather 토큰 |

## 흐름

### 1. Trigger — Telegram Watch Updates

### 2. Filter — 온보딩만

조건 (OR):

- `{{1.message.text}}` equals `/start`
- `{{1.message.text}}` equals `/settings`
- `{{1.callback_query.data}}` is not empty

### 3. Router

#### Route A: callback_query (inline 버튼)

**HTTP > Make a request**

- Method: `POST`
- URL: `{{WEBHOOK_BASE}}/onboarding`
- Headers: `X-Webhook-Secret: {{WEBHOOK_SECRET}}`, `Content-Type: application/json`
- Body:

```json
{
  "chat_id": "{{1.callback_query.message.chat.id}}",
  "step": "callback",
  "value": "{{1.callback_query.data}}"
}
```

**Telegram > Answer a callback query**  
- `callback_query_id`: `{{1.callback_query.id}}`

**Telegram > Edit a message** (또는 Send a message)

- `chat_id`: `{{1.callback_query.message.chat.id}}`
- `text`: `{{3.data.text}}`
- Reply markup: `{{3.data.keyboard}}` → JSON Inline Keyboard로 매핑

Inline keyboard JSON 예시 (Set variable):

```json
{
  "inline_keyboard": [
    [{"text": "국가공무원", "callback_data": "profile:national"}],
    [{"text": "지방공무원", "callback_data": "profile:local"}],
    [{"text": "국가+지방", "callback_data": "profile:mixed"}]
  ]
}
```

#### Route B: /start 또는 /settings (텍스트)

동일 HTTP `/onboarding` 호출, `step=callback` 대신:

```json
{
  "chat_id": "{{1.message.chat.id}}",
  "step": "complete",
  "value": ""
}
```

초기 `/start` 시에는 webhook이 `onboarding_complete=false`이면 키보드 단계 메시지를 반환합니다.

### 4. Data Store (webhook 미사용 시)

Make Data store 레코드 구조는 [`datastore_mapping.json`](datastore_mapping.json) 참고.

- `profile:national` → `profile=national`, flags_local=false
- `flag:police` → flags_police 토글
- `complete` → onboarding_complete=true, law_vcodes 배열 재계산

`law_vcodes` 기본값 (MVP):

```
vcode_인사_국가,vcode_복무_국가,vcode_징계_소청_국가,vcode_보수_연금_국가,vcode_예규_인사혁신
```

플래그 `local` → `vcode_지방공무원` 추가  
플래그 `police|fire|education|court_prosecution` → `vcode_특수직` 추가

## 완료 메시지 템플릿

```
설정이 저장되었습니다.
· 범위: {{profile}}
· 추가: {{flags_summary}}

이제 질문을 입력해 주세요. 예) 연가 일수, 징계 양정, 소청 기한
/settings 로 다시 변경할 수 있습니다.
```
