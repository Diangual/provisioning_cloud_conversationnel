"""Test e2e COMPLET via le chatbot : Claude -> n8n -> agent -> terraform plan.

Le chatbot POST la requete au webhook n8n (CHATBOT_DISPATCH_URL). n8n appelle
l'agent, poll le job (~30s), renvoie le message formate ; Claude le relaie.
Dry-run : aucune ressource creee.

Usage : .venv/Scripts/python.exe e2e_chat_test.py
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
    # Message complet -> Claude soumet l'outil (dry_run par defaut) -> n8n -> agent.
    turn(h, "Cree un bucket S3 versionne nomme demo-chat-e2e-2026 en eu-west-1, "
            "environnement dev. Lance le plan (dry-run), pas besoin de confirmation.")
    print("\n== Fin ==")


if __name__ == "__main__":
    main()
