"""질의응답 오케스트레이션 (Make / Telegram webhook 공용)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import openai
from dotenv import load_dotenv

from constants import DISCLAIMER, ENV_PATH, KEYWORD_NOISE_WORDS, ROOT
from law_client import LawClient, law_url
from profiles import (
    get_profile,
    onboarding_keyboard_step,
    resolve_law_whitelist,
    resolve_vcodes,
    save_profile,
)

load_dotenv(dotenv_path=ENV_PATH)

CLASSIFY_PROMPT = (ROOT / "prompts" / "classify_prompt.txt").read_text(encoding="utf-8")
ANSWER_PROMPT = (ROOT / "prompts" / "answer_prompt.txt").read_text(encoding="utf-8")

VCODES_CFG = json.loads((ROOT / "config" / "vcodes.json").read_text(encoding="utf-8"))


def clean_keyword(keyword: str) -> str:
    cleaned = keyword
    for noise in KEYWORD_NOISE_WORDS:
        cleaned = cleaned.replace(noise, "")
    return cleaned.strip() or keyword


def _openai_client() -> openai.OpenAI:
    key = os.getenv("OPENAI_API_KEY", "")
    return openai.OpenAI(api_key=key)


def classify(question: str, profile: dict[str, Any]) -> dict[str, Any]:
    client = _openai_client()
    profile_summary = (
        f"profile={profile.get('profile')}, flags={profile.get('flags')}, "
        f"vcodes={profile.get('law_vcodes', [])}"
    )
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": CLASSIFY_PROMPT},
            {"role": "user", "content": f"{profile_summary}\n\n질문: {question}"},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=250,
    )
    return json.loads(resp.choices[0].message.content)


def _vcode_keys_for_subtopic(subtopic: str, profile: dict) -> list[str]:
    mapping = VCODES_CFG.get("subtopic_to_vcodes", {})
    keys = list(mapping.get(subtopic, [])) if subtopic else []
    if not keys:
        keys = resolve_vcodes(profile)
    else:
        allowed = set(resolve_vcodes(profile))
        keys = [k for k in keys if k in allowed]
    return keys or resolve_vcodes(profile)


def gather_articles(
    client: LawClient,
    keyword: str,
    profile: dict[str, Any],
    subtopic: str,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """캐시 → 맞춤형 API → CSV 순으로 조문 수집."""
    vkeys = _vcode_keys_for_subtopic(subtopic, profile)
    cached = client.search_cache(keyword, vkeys, limit=limit)
    if cached:
        return cached

    merged: list[dict[str, Any]] = []
    for vk in vkeys[:4]:
        rows = client.search_custom_articles(keyword, vk, display=10)
        merged.extend(rows)
        if len(merged) >= limit:
            break

    if merged:
        return merged[:limit]

    whitelist = resolve_law_whitelist(profile)
    return client.search_laws_in_scope(keyword, whitelist, limit=limit)


def generate_answer(
    question: str,
    articles: list[dict[str, Any]],
    profile: dict[str, Any],
) -> dict[str, Any]:
    client = _openai_client()
    context_lines = []
    for i, a in enumerate(articles, 1):
        law = a.get("법령명", "")
        art = a.get("조문번호", "") or a.get("법령구분명", "")
        title = a.get("조문제목", "")
        body = a.get("조문내용", "") or f"{law} (메타 검색 결과, 조문 본문은 링크 참조)"
        url = a.get("url") or law_url(law)
        context_lines.append(
            f"[{i}] {law} {art} {title}\n시행: {a.get('시행일자', '')}\n{body}\nURL: {url}"
        )
    context = "\n\n".join(context_lines) or "(제공 조문 없음)"
    flags = profile.get("flags", {})
    scope_note = ""
    if flags.get("local"):
        scope_note += " 지방공무원법 적용 여부 확인."
    if any(flags.get(k) for k in ("police", "fire", "education", "court_prosecution")):
        scope_note += " 특수직별 별도 법령이 있을 수 있음."

    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": ANSWER_PROMPT},
            {
                "role": "user",
                "content": (
                    f"프로필: {profile.get('profile')}, flags={flags}.{scope_note}\n\n"
                    f"[제공 조문]\n{context}\n\n[질문]\n{question}"
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_tokens=1500,
    )
    result = json.loads(resp.choices[0].message.content)
    result["answer"] = (result.get("answer") or "") + DISCLAIMER
    return result


def format_telegram_reply(payload: dict[str, Any]) -> str:
    lines = [payload.get("answer", "")]
    citations = payload.get("citations") or []
    if citations:
        lines.append("\n📎 **참조**")
        for c in citations:
            law = c.get("law", "")
            art = c.get("article", "")
            url = c.get("url", law_url(law) if law else "")
            lines.append(f"- {law} {art}: {url}")
    return "\n".join(lines)


def handle_question(chat_id: str, question: str) -> dict[str, Any]:
    profile = get_profile(chat_id)
    if not profile.get("onboarding_complete") and not question.startswith("/"):
        kb = onboarding_keyboard_step(profile)
        return {
            "type": "onboarding",
            "text": kb["text"],
            "keyboard": kb["keyboard"],
        }

    if question.strip() in ("/start", "/settings"):
        kb = onboarding_keyboard_step(profile)
        return {"type": "onboarding", "text": kb["text"], "keyboard": kb["keyboard"]}

    try:
        intent_data = classify(question, profile)
    except Exception as e:
        return {"type": "error", "text": f"의도 분류 오류: {e}"}

    intent = intent_data.get("intent", "general")
    keyword = clean_keyword(intent_data.get("keyword") or question)
    subtopic = intent_data.get("subtopic", "")

    if intent == "general":
        return {
            "type": "text",
            "text": intent_data.get("response")
            or "인사·복무·징계 관련 질문을 입력해 주세요. 예: 연가 일수, 징계 종류, 소청 기한",
        }

    client = LawClient()

    if intent == "prec":
        try:
            data = client.search_precedents(keyword)
            prec = data.get("PrecSearch", data)
            total = int(prec.get("totalCnt", 0)) if isinstance(prec, dict) else 0
            rows = prec.get("prec", []) if isinstance(prec, dict) else []
            if isinstance(rows, dict):
                rows = [rows]
            summary_lines = [f"판례 검색 '{keyword}': {total}건"]
            for row in rows[:3]:
                name = row.get("사건명", "")
                summary_lines.append(f"· {name}")
            return {
                "type": "prec",
                "text": "\n".join(summary_lines) + DISCLAIMER,
                "raw": data,
            }
        except Exception as e:
            return {"type": "error", "text": f"판례 검색 오류: {e}"}

    articles = gather_articles(client, keyword, profile, subtopic)
    try:
        answer_payload = generate_answer(question, articles, profile)
    except Exception as e:
        return {"type": "error", "text": f"답변 생성 오류: {e}"}

    return {
        "type": "answer",
        "text": format_telegram_reply(answer_payload),
        "citations": answer_payload.get("citations"),
        "articles_used": len(articles),
        "intent": intent,
        "keyword": keyword,
        "subtopic": subtopic,
    }
