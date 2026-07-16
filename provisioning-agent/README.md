# Provisioning Agent (AWS et VMware)

Cœur technique de l'architecture **Chatbot → n8n → Agent**. C'est le composant
qui *exécute réellement* le provisioning cloud, de façon sécurisée et traçable.
Il est **agnostique du canal** : n8n l'appelle aujourd'hui, une CLI ou un pipeline
CI/CD pourrait l'appeler demain via le même contrat HTTP.

> Ce composant est **distinct** du Terraform à la racine du repo, qui sert à
> *héberger n8n*. Ici, on provisionne l'infra **des utilisateurs**.

## Principes de conception

1. **On ne génère jamais de logique d'infra à la volée.** On versionne des
   modules Terraform paramétrés (`terraform/modules/`) et on les instancie avec
   des variables validées. (Évite l'anti-pattern « TF jetable par requête ».)
2. **State isolé par ressource** : `s3://<bucket>/provisioned/<env>/<resource_id>/terraform.tfstate`.
   → destroy ciblé, pas de lock partagé, apply idempotent.
3. **Garde-fous côté serveur** (`app/guardrails.py`) : on ne fait jamais confiance
   à la sortie du LLM. Régions, types, nommage et budget validés avant exécution.
4. **Dry-run par défaut** : un `apply` réel exige `dry_run=false` **ET** le
   garde-fou global `AGENT_ALLOW_APPLY=true`. Human-in-the-loop par construction.
5. **Async** : `POST /v1/provision` rend la main immédiatement ; n8n poll
   `GET /v1/jobs/{id}` (le provisioning peut durer plusieurs minutes).

## Lancer en local

```bash
cd provisioning-agent
python -m venv .venv && . .venv/Scripts/activate   # Windows
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8088
```

Docs interactives : http://localhost:8088/docs

## Tester avec de vrais credentials AWS (smoke test bout-en-bout)

Le `plan`/`apply` réel nécessite des credentials AWS valides. Deux options :

```bash
# Option A — variables d'environnement (avant de lancer uvicorn)
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_SESSION_TOKEN=...        # si credentials temporaires
export AWS_DEFAULT_REGION=us-east-1

# Option B — profil nommé ~/.aws/credentials
# dans .env : AGENT_AWS_PROFILE=mon-profil
```

Terraform hérite de ces credentials via la chaîne standard AWS. Déroulé :

```bash
# 1) Dry-run (defaut) : init + plan, AUCUNE ressource creee
curl -s -X POST http://127.0.0.1:8088/v1/provision -H "Content-Type: application/json" \
  -d '{"intent":"create_storage","resource_type":"s3_bucket","environment":"dev",
       "user_id":"u@ex.com","params":{"name":"demo-pfe-bucket-2026","region":"us-east-1","versioning":true}}'
# -> { "job_id": "...", "state": "pending", ... }

# 2) Poll jusqu'a l'etat terminal
curl -s http://127.0.0.1:8088/v1/jobs/<job_id>
# dry-run OK -> { "state": "succeeded", "outputs": { "applied": false, "mode": "plan" } }

# 3) Apply REEL : exige dry_run=false ET AGENT_ALLOW_APPLY=true (relancer uvicorn)
#    Ajouter "dry_run": false au corps de la requete.
```

> ⚠️ L'apply réel crée des ressources facturables. Garde `AGENT_ALLOW_APPLY=false`
> tant que tu n'es pas prêt ; le dry-run suffit pour valider le flux complet.

## Contrat HTTP (ce que n8n consomme)

```http
POST /v1/provision
{
  "intent": "create_storage",
  "cloud": "aws",
  "resource_type": "s3_bucket",
  "environment": "dev",
  "user_id": "touba.cisse@orange-sonatel.com",
  "dry_run": true,
  "params": { "name": "prod-logs-bucket-2026", "region": "us-east-1", "versioning": true }
}
-> 202 { "job_id": "...", "state": "pending", "resource_id": "s3-prod-logs-bucket-2026", ... }

GET /v1/jobs/{job_id}   -> { "state": "succeeded", "outputs": {...}, "cost_estimate": {...} }
```

## Tests

```bash
pip install -r requirements.txt
pytest
```

## Limites connues / prochaines itérations

- **Store de jobs en mémoire** → remplacer par Redis + file (RQ/Celery/Temporal).
- **destroy** : stub (nécessite un store persistant des variables d'origine).
- **Estimation de coût** : stub → brancher l'AWS Pricing API.
- **Ressources** : seul `s3_bucket` est implémenté ; EC2/RDS = ajouter un module
  + une entrée dans `app/resources.py:REGISTRY`.
- **Auth** : aucune en v1 → ajouter une vérif de token (n8n ↔ agent) avant prod.
```
