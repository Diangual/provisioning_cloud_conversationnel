"""API du chatbot (FastAPI) + UI minimale.

  GET  /              -> page de chat (static/index.html)
  POST /v1/chat       -> { session_id, message } -> { reply }
  POST /v1/chat/reset -> { session_id }          -> réinitialise la conversation
  GET  /healthz
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .agent import run_turn
from .config import settings, get_model
from .sessions import store

app = FastAPI(title="Cloud Provisioning Chatbot", version="0.1.0")

STATIC_DIR = Path(__file__).resolve().parent / "static"


class ChatRequest(BaseModel):
    session_id: str
    message: str
    user_id: str | None = None


class ResetRequest(BaseModel):
    session_id: str


@app.get("/healthz")
def healthz() -> dict:
    return {
        "status": "ok",
        "provider": settings.model_provider,
        "model": get_model(),
        "dispatch_url": settings.dispatch_url or None,
    }


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/v1/chat")
def chat(req: ChatRequest) -> dict:
    history = store.history(req.session_id)
    user_id = req.user_id or settings.default_user_id
    try:
        reply = run_turn(history, req.message, user_id)
    except Exception as exc:
        # Gestion générique des erreurs d'API
        error_msg = str(exc).lower()
        if "authentication" in error_msg or "api key" in error_msg or "invalid key" in error_msg:
            provider = settings.model_provider.capitalize()
            raise HTTPException(
                status_code=502,
                detail=f"Erreur d'authentification avec {provider}. Vérifiez la clé API correspondante ({provider.upper()}_API_KEY)."
            )
        # Erreur réseau ou autre
        raise HTTPException(status_code=502, detail=f"Erreur API {settings.model_provider}: {exc}")
    return {"reply": reply, "session_id": req.session_id}


@app.post("/v1/chat/reset")
def reset(req: ResetRequest) -> dict:
    store.reset(req.session_id)
    return {"status": "reset", "session_id": req.session_id}