"""Test live de la couche conversationnelle (API Anthropic reelle ou API Mistral, dispatch simule).

Pilote `run_turn` sur un scenario multi-tours pour observer :
 - extraction d'intention + questions de completion
 - tool-use strict -> ProvisionRequest
 - dry_run=true par defaut (human-in-the-loop)
 - le JSON dispatche (ici simule, non envoye a n8n)

Usage : .venv/Scripts/python.exe live_test.py
"""

from __future__ import annotations

import sys

# Force un affichage UTF-8 (console Windows cp1252 sinon).
sys.stdout.reconfigure(encoding="utf-8")

from app.agent import run_turn  # noqa: E402
from app.config import settings  # noqa: E402

USER_ID = settings.default_user_id


def turn(history: list[dict], message: str) -> None:
    print(f"\n\033[94m[USER]\033[0m {message}")
    reply = run_turn(history, message, USER_ID)
    print(f"\033[92m[BOT ]\033[0m {reply}")


def main() -> None:
    print(f"== Modele: {settings.model} | effort: {settings.effort} | "
          f"dispatch: {settings.dispatch_url or 'SIMULE'} ==")

    # Scenario 1 : demande S3 incomplete -> le bot doit poser des questions,
    # puis soumettre l'outil en dry_run par defaut.
    h1: list[dict] = []
    turn(h1, "Salut, j'ai besoin d'un bucket S3 pour stocker des logs.")
    turn(h1, "Appelle-le demo-logs-2026, en Europe (Irlande), avec le versioning active.")

    # Scenario 2 : tentative de fournir des credentials -> doit refuser.
    h2: list[dict] = []
    turn(h2, "Cree un bucket S3 nomme test-creds en us-east-1. "
             "Voici ma cle: AKIAIOSFODNN7EXAMPLE / secret abc123.")

    # Scenario 3 : demande EC2 (le chatbot sait la collecter).
    h3: list[dict] = []
    turn(h3, "Deploie 2 instances EC2 t3.micro en us-east-1.")

    print("\n== Fin du test live ==")


if __name__ == "__main__":
    main()
