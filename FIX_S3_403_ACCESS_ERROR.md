# Fix S3 Access Issues - Erreur 403 Forbidden

## 🔴 Problème
L'agent de provisioning ne peut pas accéder au bucket S3 `prov-agent-tfstate-894759051516` pour stocker l'état Terraform.

**Erreur:** `403 Forbidden` (Permission Denied)

---

## 🔍 Diagnostics (à faire d'abord)

### Windows PowerShell
```powershell
.\scripts\diagnose-s3-access.ps1
```

### Linux/Mac
```bash
bash ./scripts/diagnose-s3-access.sh
```

Ceci vérifiera :
- ✅ Accès AWS CLI
- ✅ Identité AWS (compte, rôle/utilisateur)
- ✅ Existence du bucket S3
- ✅ Permissions IAM
- ✅ État Terraform

---

## 💡 Solutions Possibles (par ordre de probabilité)

### Solution 1 : Le bucket n'existe pas

**Symptôme :** `NoSuchBucket` error

**Résolution :**
```bash
# Créer le bucket
aws s3api create-bucket \
  --bucket prov-agent-tfstate-894759051516 \
  --region eu-west-1 \
  --create-bucket-configuration LocationConstraint=eu-west-1

# Vérifier
aws s3 ls s3://prov-agent-tfstate-894759051516 --region eu-west-1
```

---

### Solution 2 : Permissions IAM insuffisantes

**Symptôme :** `AccessDenied` ou `403 Forbidden`

**Résolution :**

1. **Identifiez votre utilisateur/rôle AWS :**
```bash
aws sts get-caller-identity
```

2. **Créer une politique IAM S3 :**

Allez dans **AWS Console → IAM → Policies** et créez une nouvelle politique :

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "TerraformStateAccess",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::prov-agent-tfstate-894759051516",
        "arn:aws:s3:::prov-agent-tfstate-894759051516/*"
      ]
    },
    {
      "Sid": "DynamoDBLocking",
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:DeleteItem",
        "dynamodb:DescribeTable"
      ],
      "Resource": "arn:aws:dynamodb:eu-west-1:*:table/terraform-locks"
    }
  ]
}
```

3. **Attachez cette politique à votre utilisateur :**
```bash
# Si vous êtes un utilisateur IAM
aws iam attach-user-policy \
  --user-name YOUR-USERNAME \
  --policy-arn arn:aws:iam::aws:policy/custom-terraform-state

# Ou si vous avez un rôle
aws iam attach-role-policy \
  --role-name YOUR-ROLE-NAME \
  --policy-arn arn:aws:iam::aws:policy/custom-terraform-state
```

---

### Solution 3 : Credentials AWS incorrectes ou expirées

**Symptôme :** `InvalidClientTokenId` ou `SignatureDoesNotMatch`

**Résolution :**

1. **Vérifiez vos credentials actuellement actives :**
```bash
aws sts get-caller-identity
```

2. **Si le résultat est vide ou erroné, régénérez les credentials :**

Dans **AWS Console → IAM** :
- Supprimez les anciennes clés d'accès
- Créez une nouvelle paire de clés
- Exportez les variables d'environnement :

```bash
export AWS_ACCESS_KEY_ID=AKIA...
export AWS_SECRET_ACCESS_KEY=...
export AWS_DEFAULT_REGION=eu-west-1
```

3. **Vérifiez à nouveau :**
```bash
aws sts get-caller-identity
```

---

### Solution 4 : Bucket existe mais région incorrecte

**Symptôme :** `PermanentRedirect` ou `NoSuchBucket`

**Résolution :**

```bash
# Lister tous les buckets
aws s3 ls

# Vérifier le bucket dans la bonne région
aws s3api get-bucket-location --bucket prov-agent-tfstate-894759051516

# Le bucket doit être en eu-west-1
# Si la région est mauvaise, créez-en un nouveau avec la bonne région
aws s3api create-bucket \
  --bucket prov-agent-tfstate-894759051516-eu-west-1 \
  --region eu-west-1 \
  --create-bucket-configuration LocationConstraint=eu-west-1
```

---

### Solution 5 : Bucket bloqué (Block Public Access)

**Symptôme :** `AccessDenied` même avec les bonnes permissions

**Résolution :**

```bash
# Vérifier les paramètres de Block Public Access
aws s3api get-public-access-block \
  --bucket prov-agent-tfstate-894759051516

# Si blocké, mettre à jour (pour un bucket privé de Terraform)
aws s3api put-public-access-block \
  --bucket prov-agent-tfstate-894759051516 \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

---

### Solution 6 : Vérifier l'état Terraform existant

**Symptôme :** Fichier d'état corrompu ou inaccessible

**Résolution :**

```bash
# Lister tous les fichiers d'état
aws s3 ls s3://prov-agent-tfstate-894759051516/provisioned/ --recursive

# Vérifier un fichier d'état
aws s3 ls s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/

# Télécharger et inspecter
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/terraform.tfstate - | head -100
```

---

## 📋 Checklist de Vérification

Avant de relancer le provisioning :

```
☐ AWS credentials configurées (export AWS_ACCESS_KEY_ID=...)
☐ Bucket S3 existe: aws s3 ls s3://prov-agent-tfstate-894759051516
☐ Permissions IAM incluent s3:GetObject, s3:PutObject, s3:ListBucket
☐ Région correcte (eu-west-1)
☐ Test simple: aws s3 cp test.txt s3://prov-agent-tfstate-894759051516/
☐ Terraform state bucket accessible: aws s3 ls s3://prov-agent-tfstate-894759051516/provisioned/
```

---

## 🚀 Relancer le Provisioning

### Étape 1 : Test avec dry_run=true (simulation)
```json
{
  "intent": "create_storage",
  "cloud": "aws",
  "resource_type": "s3_bucket",
  "environment": "dev",
  "params": {
    "name": "test-s3",
    "region": "eu-west-1",
    "versioning": true
  },
  "user_id": "user@example.com",
  "dry_run": true  // ← Simulation d'abord!
}
```

### Étape 2 : Vérifier les logs
```bash
# Voir les logs du provisioning agent
curl http://localhost:8088/v1/jobs/{job_id}

# Voir les logs détaillés Terraform
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/terraform.tfstate - | jq .
```

### Étape 3 : Alors seulement, appliquer réellement
```json
{
  ...
  "dry_run": false  // ← Création réelle
}
```

---

## 🆘 Debug Avancé

### Activer les logs détaillés Terraform
```bash
export TF_LOG=DEBUG
export TF_LOG_PATH=/tmp/terraform.log
```

### Afficher la configuration Terraform générée
```bash
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/main.tf -
aws s3 cp s3://prov-agent-tfstate-894759051516/provisioned/dev/test-s3/terraform.tfvars -
```

### Relancer manuellement Terraform
```bash
cd /tmp/provisioning-agent-work/dev/test-s3
terraform init -upgrade
terraform plan -out=tfplan
terraform apply tfplan
```

---

## 📞 Support

Si le problème persiste après avoir suivi cette guide :

1. Collectez les logs :
```bash
# Logs de l'agent
ps aux | grep uvicorn
tail -f /var/log/provisioning-agent.log

# Logs AWS
aws cloudtrail lookup-events --max-results 10
```

2. Vérifiez les permissions complètes :
```bash
aws iam get-user-policy YOUR-USERNAME
aws iam list-attached-user-policies YOUR-USERNAME
```

3. Testez directement le bucket :
```bash
echo "test" > test.txt
aws s3 cp test.txt s3://prov-agent-tfstate-894759051516/test-debug/
aws s3 ls s3://prov-agent-tfstate-894759051516/test-debug/
aws s3 rm s3://prov-agent-tfstate-894759051516/test-debug/test.txt
```

---

**Statut :** Fix ces étapes et le provisioning devrait fonctionner ! 🚀
