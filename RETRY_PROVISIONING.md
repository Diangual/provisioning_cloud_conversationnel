# 🚀 Relancer le Provisioning Après Correction S3

Après avoir fixé les problèmes d'accès S3, voici comment relancer le provisioning de votre bucket.

---

## 📋 Prérequis

- ✅ S3 bucket créé et accessible : `prov-agent-tfstate-894759051516`
- ✅ Permissions IAM configurées
- ✅ Agent de provisioning en cours d'exécution
- ✅ Chatbot en cours d'exécution
- ✅ n8n en cours d'exécution

Vérifiez :
```bash
# S3 bucket
aws s3 ls s3://prov-agent-tfstate-894759051516 --region eu-west-1

# Health checks
curl http://localhost:8088/healthz  # Agent
curl http://localhost:8090/healthz  # Chatbot
curl http://localhost:5678/healthz  # n8n (si lancé)
```

---

## 🔄 Étape 1 : Simulation (dry_run=true)

**Toujours tester d'abord avec une simulation !**

### Option A : Via cURL

```bash
curl -X POST http://localhost:8088/v1/provision \
  -H "Content-Type: application/json" \
  -d '{
    "intent": "create_storage",
    "cloud": "aws",
    "resource_type": "s3_bucket",
    "environment": "dev",
    "params": {
      "name": "test-s3",
      "region": "eu-west-1",
      "versioning": true
    },
    "user_id": "demo-user@example.com",
    "dry_run": true
  }'
```

Réponse attendue :
```json
{
  "job_id": "abc123...",
  "state": "pending",
  "resource_type": "s3_bucket",
  "dry_run": true,
  ...
}
```

### Option B : Via le Chatbot

Accédez à http://localhost:8090 et écrivez :

```
Je veux créer un bucket S3 nommé 'test-s3' en eu-west-1 avec versioning
```

Le chatbot va :
1. Extraire les paramètres
2. Appeler l'agent
3. Vous montrer le résultat du plan Terraform

---

## ✅ Étape 2 : Vérifier le Résultat de la Simulation

### Récupérer le statut du job

```bash
curl http://localhost:8088/v1/jobs/{job_id}
```

Cherchez un `state` qui passe par :
1. `pending` → `running` → `succeeded` (ou `failed`)

Exemple :
```json
{
  "job_id": "abc123",
  "state": "succeeded",
  "resource_type": "s3_bucket",
  "resource_id": "test-s3",
  "dry_run": true,
  "outputs": {
    "bucket_name": "test-s3",
    "region": "eu-west-1"
  }
}
```

### Vérifier les logs Terraform

```bash
# Lister les fichiers générés
aws s3 ls s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/

# Voir le plan
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/tfplan -

# Voir les logs
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/terraform.log -
```

### ✅ Si la simulation réussit

Great! Passez à l'étape 3.

### ❌ Si la simulation échoue

Consultez les logs d'erreur :
```bash
# Voir les logs détaillés
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/error.log -

# Ou vérifier l'output de l'agent
curl http://localhost:8088/v1/jobs/{job_id}
```

Communes erreurs :
- `ValidationError` → Paramètres invalides (voir guardrails.py)
- `TerraformError` → Problème Terraform
- `S3AccessError` → Permissions S3 insuffisantes

---

## 🔥 Étape 3 : Appliquer Réellement (dry_run=false)

**⚠️ ATTENTION:** Ceci va créer des ressources AWS réelles et vous serez facturé !

Vérifiez d'abord :
1. ✅ La simulation a réussi (Étape 2)
2. ✅ `AGENT_ALLOW_APPLY=true` dans `.env` de l'agent
3. ✅ Vous avez les bonnes credentials AWS

### Option A : Via cURL

```bash
curl -X POST http://localhost:8088/v1/provision \
  -H "Content-Type: application/json" \
  -d '{
    "intent": "create_storage",
    "cloud": "aws",
    "resource_type": "s3_bucket",
    "environment": "dev",
    "params": {
      "name": "test-s3",
      "region": "eu-west-1",
      "versioning": true
    },
    "user_id": "demo-user@example.com",
    "dry_run": false
  }'
```

### Option B : Via le Chatbot

Écrivez dans le chatbot :
```
Créer RÉELLEMENT le bucket S3 nommé 'test-s3' en eu-west-1 avec versioning
```

Le chatbot va demander une confirmation.

---

## ✅ Étape 4 : Vérifier la Création Réelle

### Récupérer le statut

```bash
curl http://localhost:8088/v1/jobs/{job_id}
```

Attendez que le statut passe à `succeeded`.

### Vérifier le bucket AWS

```bash
# Lister les buckets
aws s3 ls

# Vérifier le bucket créé
aws s3 ls s3://test-s3/

# Vérifier les paramètres
aws s3api head-bucket --bucket test-s3 --region eu-west-1
aws s3api get-bucket-versioning --bucket test-s3 --region eu-west-1
```

### Vérifier l'état Terraform

```bash
# L'état est maintenant sauvegardé dans S3
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/terraform.tfstate - | jq .
```

---

## 🧹 Nettoyage (Optionnel)

Si vous voulez supprimer le bucket :

```bash
# Via API
curl -X POST http://localhost:8088/v1/jobs/{job_id}/destroy

# Ou directement AWS
aws s3 rb s3://test-s3 --force --region eu-west-1
```

---

## 📊 Résumé des États du Job

| État | Signification | Action |
|------|---------------|--------|
| `pending` | En attente d'exécution | Attendez... |
| `running` | Terraform en cours | Attendez... |
| `succeeded` | ✅ Succès | Vérifiez les outputs |
| `failed` | ❌ Erreur | Consultez les logs d'erreur |

---

## 💡 Conseils

1. **Toujours tester avec `dry_run=true` d'abord**
2. **Gardez les IDs de job pour le tracking**
3. **Vérifiez les coûts estimés avant `dry_run=false`**
4. **Utilisez des noms descriptifs pour tracer**
5. **Monitorer les logs CloudWatch**

---

## 🆘 Dépannage

### Le job reste en "pending"

```bash
# Redémarrer l'agent
ps aux | grep uvicorn
kill <PID>

# Relancer
python -m uvicorn app.main:app --port 8088
```

### "AGENT_ALLOW_APPLY is False"

```bash
# Vérifier .env
cat provisioning-agent/.env | grep ALLOW_APPLY

# Activer si nécessaire
export AGENT_ALLOW_APPLY=true
```

### Erreur S3 après le fix

```bash
# Re-diagnostiquer
.\scripts\diagnose-s3-access.ps1

# Re-fixer si nécessaire
.\scripts\fix-s3-access.ps1 -CreateBucket -CreateDynamoDB
```

---

**✨ Vous êtes prêt à provisionner des ressources AWS ! 🚀**
