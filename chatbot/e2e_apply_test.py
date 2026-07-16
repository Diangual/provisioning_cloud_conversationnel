"""Test e2e APPLY REEL via le chatbot, avec human-in-the-loop.

Tour 1 : l'utilisateur demande une creation reelle -> le bot recapitule et
         demande confirmation (il NE soumet PAS encore).
Tour 2 : l'utilisateur confirme -> le bot soumet dry_run=false -> n8n -> agent
         -> terraform apply -> bucket cree -> message relaye.

Usage : .venv/Scripts/python.exe e2e_apply_test.py
"""
from __future__ import annotations

import sys

sys.stdout.reconfigure(encoding="utf-8")

from app.agent import run_turn  # noqa: E402
from app.config import settings  # noqa: E402


def turn(history: list[dict], message: str) -> None:
    print(f"\n[USER] {message}")
    reply = run_turn(history, message, settings.default_user_id)
    print(f"[BOT ] {reply}")


def main() -> None:
    print(f"== dispatch -> {settings.dispatch_url} ==")
    h: list[dict] = []
    turn(h, "Je veux CREER REELLEMENT (pas un plan) un bucket S3 versionne nomme "
            "pfe-chatbot-apply-894759051516 en eu-west-1, environnement dev.")
    turn(h, "Oui je confirme la creation reelle. Vas-y.")
    print("\n== Fin ==")


if __name__ == "__main__":
    main()
