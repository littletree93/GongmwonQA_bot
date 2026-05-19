# GongmwonQA_bot

국가공무원 인사·복무·징계 법령 Q&A API (국가법령정보 Open API + OpenAI).  
Make.com 텔레그램 봇이 `POST /ask` 로 호출합니다.

**이 디렉터리만** GitHub에 올려 Render에 배포할 수 있습니다.

## 구성

| 경로 | 설명 |
|------|------|
| `code/webhook_app.py` | FastAPI (`/ask`, `/onboarding`, `/health`) |
| `config/vcodes.json` | 맞춤형 분류코드·법령 목록 |
| `data/법령검색목록_법령.csv` | 법령 CSV 폴백 (자체 포함) |
| `make/` | Make 시나리오 설계 |
| `docs/DEPLOY_PRODUCTION.md` | 본운영 배포 |

## 로컬 실행

```bash
cp .env.example .env   # Windows: copy .env.example .env
# .env 에 LAW_OC, OPENAI_API_KEY, WEBHOOK_SECRET 입력

pip install -r requirements.txt
cd code
uvicorn webhook_app:app --reload --port 8765
```

`http://127.0.0.1:8765/health` 확인.

## GitHub에 이 폴더만 push

```bash
cd GongmwonQA_bot
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/<USER>/GongmwonQA_bot.git
git push -u origin main
```

## Render + Make

[`docs/DEPLOY_PRODUCTION.md`](docs/DEPLOY_PRODUCTION.md) 참고.

- `WEBHOOK_BASE` = `https://<앱>.onrender.com`
- Make: [`make/Bot_Main.blueprint.md`](make/Bot_Main.blueprint.md)

## 맞춤형 분류코드

[`config/applied_services.json`](config/applied_services.json) · [`config/vcodes.json`](config/vcodes.json)

## 면책

법률 자문이 아닙니다. 중요 사안은 소관 기관·공식 절차를 이용하세요.
