# 국가법령정보 Open API 신청 가이드

공무원 인사·복무·징계 텔레그램 챗봇 MVP에 필요한 API 신청 절차입니다.

## 1. 계정 및 사전 준비

1. [국가법령정보 공동활용](https://open.law.go.kr) 회원 가입
2. **활용 신청** 메뉴에서 아래 API를 각각 신청 (MVP 4종 + 판례 선택)
3. **서버 IP 등록**
   - Make.com만 사용: **Dedicated IP** 옵션 구매 후 해당 IP 등록
   - 본 저장소 webhook 사용: VPS/로컬 고정 IP 등록
4. 승인 후 **익일**부터 API 사용 가능

신청 대상 목록은 [`config/api_applications.json`](../config/api_applications.json) 참고.

## 2. 맞춤형 분류(vcode) 생성

1. [맞춤형 분류 가이드](https://open.law.go.kr/LSO/cuCtgr/cuCategoryGuide.do)에서 **7개 분류** 생성
2. 각 분류에 [`config/vcodes.json`](../config/vcodes.json)의 `laws` / `admrul` 항목을 등록
3. 발급된 **14자리 vcode**를 `vcodes.json`의 `open_law_vcode` 필드에 반영

| 내부 키 | 용도 |
|---------|------|
| `vcode_인사_국가` | 임용·승진·평가 |
| `vcode_복무_국가` | 복무·휴가·윤리 |
| `vcode_징계_소청_국가` | 징계·소청·고충 |
| `vcode_보수_연금_국가` | 보수·연금 |
| `vcode_예규_인사혁신` | 행정규칙(예규), target=admrul |
| `vcode_지방공무원` | 지방공무원 (확장) |
| `vcode_특수직` | 경찰·소방·교육 등 (확장) |

**MVP**: 상위 5개(인사·복무·징계·보수·예규)만 먼저 신청·등록.

## 3. 환경 변수

이 저장소 루트 `.env`에 추가 (`.env.example` 복사):

```env
LAW_OC=your_open_law_id
OPENAI_API_KEY=sk-...
TELEGRAM_BOT_TOKEN=...
WEBHOOK_SECRET=random_secret_for_make
```

## 4. vcode 미승인 시 동작

API 승인 전에는 [`data/법령검색목록_법령.csv`](../data/법령검색목록_법령.csv)로 프로필별 법령명 화이트리스트 검색을 합니다. vcode가 설정되면 맞춤형 조문 API를 우선 사용합니다.

## 5. 검증

```bash
cd code
python -c "from law_client import LawClient; c=LawClient(); print(c.search_laws_in_scope('연가', ['국가공무원 복무규정'], limit=3))"
```
