# 🔧 S3 Access Error - Quick Fix Guide

## ⏱️ Résolution rapide (5 minutes)

### Option 1: Auto-Fix (Recommandé - fait tout automatiquement)

```powershell
# Windows PowerShell
.\scripts\fix-s3-access.ps1 -CreateBucket -CreateDynamoDB
```

```bash
# Linux/Mac
bash ./scripts/fix-s3-access.sh prov-agent-tfstate-894759051516 eu-west-1 --create-bucket --create-dynamodb
```

✅ Ceci va :
- ✓ Créer le bucket S3 s'il n'existe pas
- ✓ Activer le versioning
- ✓ Configurer le chiffrement
- ✓ Créer la table DynamoDB pour les locks
- ✓ Tester l'accès

---

### Option 2: Diagnostic Manual

Si l'auto-fix échoue, exécutez d'abord le diagnostic :

```powershell
# Windows
.\scripts\diagnose-s3-access.ps1
```

```bash
# Linux/Mac  
bash ./scripts/diagnose-s3-access.sh
```

Ceci affichera exactement quel est le problème.

---

## 🚨 Problèmes Courants

### ❌ "NoSuchBucket"
**Le bucket S3 n'existe pas**

**Fix :**
```bash
aws s3api create-bucket \
  --bucket prov-agent-tfstate-894759051516 \
  --region eu-west-1 \
  --create-bucket-configuration LocationConstraint=eu-west-1
```

---

### ❌ "403 Forbidden" / "AccessDenied"
**Vous n'avez pas les permissions**

**Fix :**
1. Allez dans **AWS Console → IAM → Policies**
2. Créez une nouvelle policy avec ce JSON :

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket",
        "s3:GetBucketVersioning",
        "s3:PutBucketVersioning"
      ],
      "Resource": [
        "arn:aws:s3:::prov-agent-tfstate-894759051516",
        "arn:aws:s3:::prov-agent-tfstate-894759051516/*"
      ]
    }
  ]
}
```

3. Attachez cette policy à votre utilisateur

---

### ❌ "InvalidClientTokenId" / "SignatureDoesNotMatch"  
**Vos credentials AWS sont invalides**

**Fix :**
```bash
# Générer de nouvelles credentials dans AWS Console
# Puis exporter :
export AWS_ACCESS_KEY_ID=AKIA...
export AWS_SECRET_ACCESS_KEY=...
export AWS_DEFAULT_REGION=eu-west-1

# Vérifier :
aws sts get-caller-identity
```

---

## ✅ After the Fix

1. **Relancez l'agent de provisioning :**
```bash
cd provisioning-agent
python -m uvicorn app.main:app --port 8088
```

2. **Testez avec dry_run=true (simulation) :**
```json
{
  "intent": "create_storage",
  "cloud": "aws",
  "resource_type": "s3_bucket",
  "params": {
    "name": "test-s3",
    "region": "eu-west-1",
    "versioning": true
  },
  "user_id": "user@example.com",
  "dry_run": true
}
```

3. **Si le test réussit, appliquez réellement :**
```json
{
  ...
  "dry_run": false
}
```

---

## 📞 Still Having Issues?

Consultez le guide complet : [FIX_S3_403_ACCESS_ERROR.md](FIX_S3_403_ACCESS_ERROR.md)

Ou envoyez les résultats du diagnostic :
```bash
.\scripts\diagnose-s3-access.ps1 | Out-String -Width 200
```

---

**Status**: Fix these steps and provisioning will work! 🚀
