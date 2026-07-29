# 🌐 Provisioning Cloud Conversationnel

![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)
![Architecture](https://img.shields.io/badge/architecture-Microservices-orange)
![Terraform](https://img.shields.io/badge/Terraform-1.5+-purple)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green)
![Vault](https://img.shields.io/badge/Vault-Integrated-black)

**Provisioning Cloud Conversationnel** est une plateforme innovante permettant aux utilisateurs de déployer des infrastructures Cloud complexes (AWS, Azure) à travers des requêtes en langage naturel. 

Ce projet repose sur une séparation stricte des responsabilités afin de garantir à la fois l'accessibilité via l'IA, la robustesse de l'orchestration et la sécurité absolue de l'exécution et des secrets.

---

## 🏗️ Architecture du Projet

L'architecture est découpée en **trois couches principales** communicantes, renforcées par une gestion centralisée des secrets via **HashiCorp Vault**.

```mermaid
graph LR
    A[Utilisateur] -->|Langage naturel| B(Chatbot / IA)
    B -->|JSON Intent| C(n8n Orchestrator)
    C -->|Webhook POST /provision| D{Provisioning Agent}
    D <-->|Auth & Secrets| E[(HashiCorp Vault)]
    D -->|Terraform Apply| F[Cloud: AWS / Azure]
```

### 1. 💬 Couche Conversationnelle (Chatbot)
- **Rôle** : Interface utilisateur en langage naturel.
- **Technologie** : Service FastAPI, interface utilisateur, Modèle IA Claude avec *Tool-use*.
- **Sécurité** : L'IA n'a **aucun accès** aux API Cloud ni aux clés. Elle se contente d'extraire les intentions (intents) et les paramètres pour construire un contrat JSON standardisé.

### 2. ⚙️ Couche d'Orchestration (n8n)
- **Rôle** : Chef d'orchestre asynchrone des opérations.
- **Technologie** : [n8n](https://n8n.io/) auto-hébergé.
- **Fonctionnement** : Reçoit la requête du chatbot, valide le format, déclenche l'Agent de Provisioning, effectue un polling pour suivre l'état du déploiement, et notifie l'utilisateur de l'avancement.

### 3. 🛡️ Couche d'Exécution (Provisioning Agent)
- **Rôle** : Exécuter la création de l'infrastructure via Terraform.
- **Technologie** : API FastAPI (`provisioning-agent/`), modules Terraform locaux.
- **Sécurité (Guardrails)** : Des garde-fous stricts tournent côté serveur (validation des régions, des tailles d'instances, des budgets) pour contrer les éventuelles hallucinations de l'IA. Un état (State S3) est isolé par ressource.

### 4. 🔐 Gestion des Secrets (HashiCorp Vault)
- **Rôle** : Chiffrer et isoler toutes les informations sensibles (mots de passe, clés Cloud).
- **Fonctionnement** :
  - Déployé avec la stack n8n.
  - Protège le mot de passe de la base de données PostgreSQL de n8n.
  - Fournit dynamiquement (via token) les credentials AWS/Azure à l'Agent de Provisioning, évitant ainsi de stocker des clés en clair dans les fichiers `.env`.

---

## 🚀 Déploiement de l'Infrastructure Centrale (n8n & Vault)

La plateforme inclut les modules Terraform nécessaires pour déployer son propre cœur (n8n + Vault) sur AWS ou Azure de façon automatisée.

### Fonctionnalités de déploiement :
- **Déploiement en une commande** (via le workflow automatisé/scripts).
- **Import automatique des workflows** n8n depuis le dossier `workflows/`.
- **Certificats SSL** : Let's Encrypt / Traefik pré-configurés.
- **Vault Auto-Unseal** : Initialisation automatique et stockage sécurisé du Root Token sur la VM.

### Structure des répertoires :
```text
n8n-workflows/
├── environments/          # 🌍 Configurations par environnement (dev/prod, aws/azure)
├── modules/               # 🔧 Modules Terraform réutilisables (n8n, azure-vm, aws-ec2)
│   └── n8n/
│       └── user-data.sh   # 📜 Script d'initialisation (Docker, n8n, Traefik, Vault)
├── workflows/             # 📋 Workflows n8n JSON (importés automatiquement)
├── chatbot/               # 🤖 Code du service Chatbot & IA
└── provisioning-agent/    # 🛠️ Code de l'agent d'exécution Terraform
```

---

## 🛠️ Configuration et Pré-requis

### Pré-requis système
Pour déployer la plateforme, vous aurez besoin de configurer votre environnement local :
- **AWS** : Installation de `aws-cli`, configuration des profils et clés SSH.
- **Azure** : Installation de `az-cli`, création d'un Service Principal (rôle Contributor).

### Configuration de Vault pour le Provisioning Agent
Dans le dossier `provisioning-agent/`, configurez le fichier `.env` pour relier l'agent au serveur Vault :

```env
# Connexion au serveur Vault
AGENT_VAULT_ADDR=http://<IP_DE_VOTRE_VM>:8200
AGENT_VAULT_TOKEN=hvs.VOTRE_ROOT_TOKEN

# Chemin des secrets Cloud dans Vault
AGENT_VAULT_AWS_CREDS_PATH=secret/aws/creds
```

*Le Root Token est généré lors du déploiement initial de la VM et se trouve dans `/opt/n8n/vault-keys.env`.*

---

## 🔒 Bonnes Pratiques et Sécurité

1. **Aucun Secret en Clair** : Utilisez toujours les commandes Vault pour injecter des clés API.
   ```bash
   sudo docker compose exec -e VAULT_TOKEN=$VAULT_TOKEN vault vault kv put secret/aws/creds AWS_ACCESS_KEY_ID="clé" AWS_SECRET_ACCESS_KEY="secret"
   ```
2. **Dry-Run par défaut** : Dans l'Agent de Provisioning, la variable `AGENT_ALLOW_APPLY=false` garantit qu'aucun déploiement réel n'a lieu sans validation humaine.
3. **Guardrails stricts** : Ne vous fiez jamais uniquement au prompt du Chatbot. Toute validation métier (budget, nomenclature) doit être encodée dans `provisioning-agent/app/guardrails.py`.
4. **Isolations des États (State S3)** : Chaque ressource provisionnée possède son propre state Terraform. Cela limite le rayon d'impact (blast radius) en cas d'erreur de destruction ou de corruption.

---

## 📚 Cycle de vie d'une requête

1. **Demande** : L'utilisateur écrit : *"Je veux un serveur Ubuntu moyen sur AWS en Europe"*.
2. **Parsing** : Le Chatbot identifie l'intention `provision_vm`, la taille `t3.medium`, et la région `eu-west-1`.
3. **Orchestration** : Le Chatbot envoie le payload JSON au Webhook de n8n.
4. **Agent** : n8n appelle l'API du Provisioning Agent (`POST /jobs`).
5. **Validation & Secrets** : L'agent valide les paramètres (Guardrails) et récupère de manière éphémère les identifiants AWS depuis **Vault**.
6. **Exécution** : Terraform lance un plan/apply. L'agent renvoie un Job ID.
7. **Suivi** : n8n poll le statut du Job ID et notifie l'utilisateur du succès avec l'adresse IP de la nouvelle machine.

---

*Ce projet a été conçu pour allier l'intuitivité de l'IA générative aux standards industriels de sécurité et d'Infrastructure-as-Code.*
