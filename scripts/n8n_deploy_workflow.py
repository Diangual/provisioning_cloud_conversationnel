"""Cree + active le workflow 0006 dans n8n via l'API REST (propriete correcte).

Pourquoi l'API et pas la CLI : la CLI import:workflow ne cree pas l'entree
shared_workflow (propriete) attendue par n8n 2.x, et n'enregistre pas le webhook
sur le process actif. L'API REST fait tout proprement (ownership + publication).

Le workflow utilise {{ $env.PROVISIONING_AGENT_URL }}, defini dans le conteneur
(docker-compose) -> http://host.docker.internal:8088.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

# Identifiants et URL lus depuis l'environnement (jamais en dur dans le depot).
#   N8N_BASE_URL : doit etre en HTTPS (le cookie n8n-auth est `Secure`),
#                  ex. l'URL ngrok du n8n local.
#   N8N_EMAIL / N8N_PASSWORD : identifiants proprietaire de l'instance.
BASE = os.environ.get("N8N_BASE_URL", "")
EMAIL = os.environ.get("N8N_EMAIL", "")
PASSWORD = os.environ.get("N8N_PASSWORD", "")
if not (BASE and EMAIL and PASSWORD):
    sys.exit("Definis N8N_BASE_URL (https), N8N_EMAIL et N8N_PASSWORD dans l'environnement.")
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "workflows" / "0006_Webhook_CloudProvisioning_Agent_Triggered.json"

wf = json.loads(SRC.read_text(encoding="utf-8"))

client = httpx.Client(
    base_url=BASE,
    timeout=30.0,
    headers={"ngrok-skip-browser-warning": "true"},
)

# 1) Login -> cookie de session
r = client.post("/rest/login", json={"emailOrLdapLoginId": EMAIL, "password": PASSWORD})
r.raise_for_status()
print("login OK")

# 2) Creation (payload minimal accepte par /rest/workflows)
payload = {
    "name": wf["name"],
    "nodes": wf["nodes"],
    "connections": wf["connections"],
    "settings": wf.get("settings", {"executionOrder": "v1"}),
}
r = client.post("/rest/workflows", json=payload)
if r.status_code >= 400:
    print("ERREUR creation:", r.status_code, r.text[:500]); sys.exit(1)
data = r.json().get("data", r.json())
wid = data["id"]
print("workflow cree, id =", wid)

# 3) Activation. n8n 2.x : PATCH active=true publie la version courante et
#    enregistre le webhook sur le process actif.
r = client.patch(f"/rest/workflows/{wid}", json={"active": True})
print("PATCH active ->", r.status_code)
if r.status_code >= 400:
    print("  corps:", r.text[:400])
    # fallback: endpoint publish dedie si present
    r2 = client.post(f"/rest/workflows/{wid}/publish", json={})
    print("POST publish ->", r2.status_code, r2.text[:200])

# 4) Verif etat
r = client.get(f"/rest/workflows/{wid}")
d = r.json().get("data", {})
print("=> active =", d.get("active"), "| name =", d.get("name"))
print("WORKFLOW_ID=" + wid)
