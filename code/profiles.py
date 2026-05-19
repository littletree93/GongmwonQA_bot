"""사용자 프로필 저장 (Make Data Store와 동일 스키마)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from constants import PROFILES_DIR, VCODES_PATH

MVP_VCODES = [
    "vcode_인사_국가",
    "vcode_복무_국가",
    "vcode_징계_소청_국가",
    "vcode_보수_연금_국가",
    "vcode_예규_인사혁신",
]

FLAG_VCODES = {
    "local": ["vcode_지방공무원"],
    "police": ["vcode_특수직"],
    "fire": ["vcode_특수직"],
    "education": ["vcode_특수직"],
    "court_prosecution": ["vcode_특수직"],
}


def _load_vcodes_config() -> dict:
    return json.loads(VCODES_PATH.read_text(encoding="utf-8"))


def default_profile(chat_id: str) -> dict[str, Any]:
    return {
        "chat_id": str(chat_id),
        "profile": "national",
        "flags": {
            "local": False,
            "police": False,
            "fire": False,
            "education": False,
            "court_prosecution": False,
        },
        "law_vcodes": list(MVP_VCODES),
        "onboarding_complete": False,
        "language": "ko",
    }


def resolve_vcodes(profile: dict[str, Any]) -> list[str]:
    """프로필·플래그에 따라 활성 vcode 목록."""
    vcodes = list(MVP_VCODES)
    if profile.get("profile") in ("local", "mixed") or profile.get("flags", {}).get("local"):
        vcodes.extend(FLAG_VCODES["local"])
    flags = profile.get("flags", {})
    for key, extra in FLAG_VCODES.items():
        if key == "local":
            continue
        if flags.get(key):
            vcodes.extend(extra)
    return list(dict.fromkeys(vcodes))


def resolve_law_whitelist(profile: dict[str, Any]) -> list[str]:
    """CSV/API 검색용 법령명 화이트리스트."""
    cfg = _load_vcodes_config()
    names: list[str] = []
    for vk in resolve_vcodes(profile):
        block = cfg.get("vcodes", {}).get(vk, {})
        names.extend(block.get("laws") or [])
        flags = profile.get("flags", {})
        groups = block.get("groups", {})
        if flags.get("police") and "police" in groups:
            names.extend(groups["police"])
        if flags.get("fire") and "fire" in groups:
            names.extend(groups["fire"])
        if flags.get("education") and "education" in groups:
            names.extend(groups["education"])
        if flags.get("court_prosecution") and "court_prosecution" in groups:
            names.extend(groups["court_prosecution"])
    return list(dict.fromkeys(names))


def _profile_path(chat_id: str) -> Path:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() else "_" for c in str(chat_id))
    return PROFILES_DIR / f"{safe}.json"


def get_profile(chat_id: str) -> dict[str, Any]:
    path = _profile_path(chat_id)
    if not path.exists():
        return default_profile(chat_id)
    return json.loads(path.read_text(encoding="utf-8"))


def save_profile(profile: dict[str, Any]) -> dict[str, Any]:
    path = _profile_path(profile["chat_id"])
    path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    profile["law_vcodes"] = resolve_vcodes(profile)
    return profile


def apply_onboarding_step(profile: dict[str, Any], step: str, value: str) -> dict[str, Any]:
    """온보딩 단계 처리."""
    if step == "profile_type":
        profile["profile"] = value  # national | local | mixed
        if value == "local":
            profile["flags"]["local"] = True
        elif value == "mixed":
            profile["flags"]["local"] = True
    elif step == "toggle_flag":
        profile["flags"][value] = not profile.get("flags", {}).get(value, False)
    elif step == "complete":
        profile["onboarding_complete"] = True
        profile["law_vcodes"] = resolve_vcodes(profile)
    return save_profile(profile)


def onboarding_keyboard_step(profile: dict[str, Any]) -> dict[str, Any]:
    """Telegram Inline Keyboard용 메타 (Make에서 매핑)."""
    if not profile.get("onboarding_complete"):
        if profile.get("profile") == "national" and not any(
            profile.get("flags", {}).get(k) for k in ("local", "police", "fire", "education")
        ):
            return {
                "text": (
                    "안녕하세요. 공무원 인사·복무·징계 법령 챗봇입니다.\n"
                    "먼저 직군 범위를 선택해 주세요."
                ),
                "keyboard": [
                    [{"text": "국가공무원", "callback_data": "profile:national"}],
                    [{"text": "지방공무원", "callback_data": "profile:local"}],
                    [{"text": "국가+지방", "callback_data": "profile:mixed"}],
                ],
            }
        return {
            "text": "특수직을 추가할까요? (복수 선택 가능, 완료는 '설정 완료')",
            "keyboard": [
                [{"text": "경찰", "callback_data": "flag:police"}],
                [{"text": "소방", "callback_data": "flag:fire"}],
                [{"text": "교육", "callback_data": "flag:education"}],
                [{"text": "군·검찰·법원", "callback_data": "flag:court_prosecution"}],
                [{"text": "지방공무원 포함", "callback_data": "flag:local"}],
                [{"text": "설정 완료", "callback_data": "complete"}],
            ],
        }
    flags = profile.get("flags", {})
    active = [k for k, v in flags.items() if v]
    return {
        "text": (
            f"현재 설정: {profile.get('profile')} / 추가: {', '.join(active) or '없음'}\n"
            "/settings 로 변경할 수 있습니다."
        ),
        "keyboard": [],
    }
