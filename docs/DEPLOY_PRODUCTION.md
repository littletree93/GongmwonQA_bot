# 본운영 배포 (GitHub → Render → Make)

이 저장소 **GongmwonQA_bot** 만 푸시해도 배포·Make 연동이 가능합니다 (상위 AI-Education 폴더 불필요).

## 아키텍처

```text
사용자 → Telegram → Make → https://<앱>.onrender.com/ask → law.go.kr + OpenAI
```

---

## 1. 이 폴더만 GitHub 저장소로 push

### 새 저장소 만들기

```powershell
cd GongmwonQA_bot
git init
git add .
git commit -m "Initial commit: GongmwonQA bot API"
git branch -M main
git remote add origin https://github.com/<USER>/GongmwonQA_bot.git
git push -u origin main
```

`.env`는 `.gitignore`에 있어 커밋되지 않습니다. `.env.example`을 참고해 로컬·Render에만 설정하세요.

### 기존 AI-Education에서 분리만 할 때

상위 repo에서는 `GongmwonQA_bot` 폴더를 제거하거나 submodule로 연결할 수 있습니다. 이 폴더만 별도 remote로 push하는 편이 단순합니다.

---

## 2. Render 배포

1. [render.com](https://render.com) → **New** → **Blueprint** (또는 Web Service)
2. GitHub **`GongmwonQA_bot`** 저장소 연결
3. [`render.yaml`](../render.yaml) 적용 시 자동 설정

수동 설정:

| 항목 | 값 |
|------|-----|
| Root Directory | *(비움)* |
| Build | `pip install -r requirements.txt` |
| Start | `cd code && uvicorn webhook_app:app --host 0.0.0.0 --port $PORT` |
| Health Check | `/health` |

### 환경 변수

| Key | 설명 |
|-----|------|
| `LAW_OC` | open.law.go.kr |
| `OPENAI_API_KEY` | OpenAI |
| `WEBHOOK_SECRET` | Make와 동일 |

확인: `https://<서비스>.onrender.com/health` → `{"status":"ok"}`

---

## 3. open.law.go.kr

Render **아웃바운드 IP**를 법제처에 등록하세요.

---

## 4. Make.com

| 변수 | 값 |
|------|-----|
| `WEBHOOK_BASE` | `https://<서비스>.onrender.com` |
| `WEBHOOK_SECRET` | Render와 동일 |

시나리오: [`make/Bot_Main.blueprint.md`](../make/Bot_Main.blueprint.md), [`make/Bot_Onboarding.blueprint.md`](../make/Bot_Onboarding.blueprint.md)

---

## 5. 포함된 데이터

| 파일 | 용도 |
|------|------|
| `data/법령검색목록_법령.csv` | API 승인 전 법령명 검색 폴백 |
| `config/vcodes.json` | 맞춤형 분류코드 (L/A 코드) |

---

## 체크리스트

- [ ] `GongmwonQA_bot` 단독 repo push
- [ ] Render `/health` OK
- [ ] 환경 변수 3개
- [ ] law.go.kr IP
- [ ] Make `WEBHOOK_BASE` 설정
