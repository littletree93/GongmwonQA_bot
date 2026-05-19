"""
FastAPI webhook — Make.com Telegram 시나리오에서 HTTP로 호출.

실행:
  pip install fastapi uvicorn
  uvicorn webhook_app:app --host 0.0.0.0 --port 8765
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent))

from constants import ENV_PATH
from profiles import apply_onboarding_step, get_profile, onboarding_keyboard_step
from qa_service import handle_question

load_dotenv(dotenv_path=ENV_PATH)

try:
    from fastapi import FastAPI, Header, HTTPException
    from pydantic import BaseModel
except ImportError as e:
    raise SystemExit("fastapi가 필요합니다: pip install fastapi uvicorn") from e

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

app = FastAPI(title="Civil Servant Law Bot API", version="1.0")


def _check_secret(x_webhook_secret: str | None) -> None:
    if WEBHOOK_SECRET and x_webhook_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")


class AskRequest(BaseModel):
    chat_id: str
    question: str


class OnboardingRequest(BaseModel):
    chat_id: str
    step: str
    value: str = ""


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(
    body: AskRequest,
    x_webhook_secret: str | None = Header(default=None),
) -> dict:
    _check_secret(x_webhook_secret)
    return handle_question(body.chat_id, body.question)


@app.post("/onboarding")
def onboarding(
    body: OnboardingRequest,
    x_webhook_secret: str | None = Header(default=None),
) -> dict:
    _check_secret(x_webhook_secret)
    profile = get_profile(body.chat_id)
    if body.step == "callback":
        # value format: profile:national | flag:police | complete
        if body.value.startswith("profile:"):
            profile = apply_onboarding_step(profile, "profile_type", body.value.split(":", 1)[1])
        elif body.value.startswith("flag:"):
            profile = apply_onboarding_step(profile, "toggle_flag", body.value.split(":", 1)[1])
        elif body.value == "complete":
            profile = apply_onboarding_step(profile, "complete", "")
    else:
        profile = apply_onboarding_step(profile, body.step, body.value)
    kb = onboarding_keyboard_step(profile)
    return {"profile": profile, "text": kb["text"], "keyboard": kb["keyboard"]}


@app.get("/profile/{chat_id}")
def get_profile_api(
    chat_id: str,
    x_webhook_secret: str | None = Header(default=None),
) -> dict:
    _check_secret(x_webhook_secret)
    return get_profile(chat_id)


@app.post("/sync")
def trigger_sync(
    x_webhook_secret: str | None = Header(default=None),
) -> dict:
    _check_secret(x_webhook_secret)
    from sync_cache import run_sync

    log = run_sync()
    return {"status": "ok", "log": log}
