# Cloud Provisioning Chatbot (Claude)

Couche **conversationnelle** de l'architecture Chatbot → n8n → Agent. Service
FastAPI autonome qui convertit le langage naturel en requête structurée
(`ProvisionRequest`) via **Claude (tool-use)**, pose les questions de complétion,
puis **POST** la requête complète au webhook n8n.

## Principes

- **Le chatbot ne touche jamais aux APIs cloud** : il produit un JSON conforme au
  contrat et l'envoie à n8n. C'est tout.
- **Jamais de credentials dans le chat** : le system prompt ([app/prompts.py](app/prompts.py))
  interdit explicitement de les collecter ; ils restent côté agent.
- **Dry-run par défaut** : Claude met `dry_run=true` sauf confirmation explicite de
  l'utilisateur pour une création réelle → human-in-the-loop.
- **Tool-use strict** : l'outil `submit_provisioning_request` a un schéma `strict`
  (régions/types en `enum`) → JSON garanti valide. Pré-validation côté chatbot,
  validation finale côté agent.
- **Modèle** : `claude-opus-4-8`, adaptive thinking + `effort: low` (extraction légère).
- **Prompt caching** : le system prompt (figé) porte `cache_control: ephemeral`.
  ⚠️ Le cache ne s'active que si le préfixe dépasse ~4096 tokens (minimum Opus) ;
  sur un prompt court il ne se déclenche pas (sans erreur).

## Lancer en local

```bash
cd chatbot
python -m venv .venv ; .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # renseigner ANTHROPIC_API_KEY ou MISTRAL_API_KEY et CHATBOT_DISPATCH_URL
uvicorn app.main:app --reload --port 8090
```

Ouvrir http://localhost:8090 (UI de chat). Exemples :
- « Crée un bucket S3 versionné nommé demo-logs-2026 en eu-west-1 »
- « Déploie 2 EC2 t3.micro en us-east-1 »

### Où pointe `CHATBOT_DISPATCH_URL` ?

| Valeur | Effet |
|--------|-------|
| _(vide)_ | Dispatch **simulé** : la requête est validée et renvoyée, rien n'est envoyé (démo sans n8n). |
| `https://<n8n>/webhook/provision` | **Recommandé** : passe par l'orchestrateur n8n (→ agent). |
| `http://127.0.0.1:8088/v1/provision` | Test local : appelle l'agent **en direct** (court-circuite n8n). |

## API

```http
POST /v1/chat        { "session_id": "...", "message": "..." }  -> { "reply": "..." }
POST /v1/chat/reset  { "session_id": "..." }
GET  /healthz
```

## Tests

```bash
pytest    # 8 tests — schéma de l'outil + dispatch (sans clé API ni réseau)
```

## Limites connues / prochaines itérations

- **Sessions en mémoire** ([app/sessions.py](app/sessions.py)) → Redis pour la prod.
- **Pas d'authentification** : `user_id` est un défaut configurable → à brancher sur un vrai SSO/IAM.
- **EC2** : le chatbot sait collecter une demande EC2, mais l'agent ne l'exécute pas
  encore (seul `s3_bucket` est implémenté côté agent) → ajouter le module + l'entrée
  registre dans `provisioning-agent/` pour boucler le cas « déploie un EC2 ».
- **Streaming** : réponses non-streamées (max_tokens 2048, suffisant pour du chat).
