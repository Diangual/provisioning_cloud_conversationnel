"""Configuration de l'agent, chargée depuis l'environnement (.env)."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Racine du composant (provisioning-agent/)
COMPONENT_ROOT = Path(__file__).resolve().parent.parent

# Charge .env dans os.environ AVANT tout lancement Terraform. pydantic-settings
# ne lit le .env que pour les variables AGENT_* ; les credentials AWS
# (AWS_ACCESS_KEY_ID/SECRET/SESSION_TOKEN, lus par Terraform via la chaîne
# standard AWS) doivent être exportés dans l'environnement, ce que fait load_dotenv.
load_dotenv(COMPONENT_ROOT / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="AGENT_", extra="ignore")

    # --- AWS ---
    aws_region: str = "us-east-1"
    # Profil AWS (~/.aws/credentials) injecté dans le provider. Si vide, la
    # chaîne standard AWS est utilisée (vars d'env AWS_ACCESS_KEY_ID/SECRET/
    # SESSION_TOKEN, rôle d'instance, SSO…) — Terraform les lit automatiquement.
    aws_profile: str = ""

    # --- vSphere (VMware) ---
    # Connexion : credentials lus par Terraform via la chaîne standard vSphere
    # (VSPHERE_SERVER / VSPHERE_USER / VSPHERE_PASSWORD dans l'environnement).
    # vCenter en lab utilise souvent un certificat auto-signé.
    vsphere_allow_unverified_ssl: bool = True
    # Inventaire par défaut (surchargé éventuellement par la requête). Ces noms
    # dépendent du vCenter cible -> renseignés dans .env, pas devinés par le LLM.
    vsphere_datacenter: str = ""
    vsphere_datastore: str = ""
    vsphere_resource_pool: str = ""   # ex: "<cluster>/Resources"
    vsphere_network: str = "VM Network"
    vsphere_template: str = ""        # modèle/VM à cloner (ex: "ubuntu-22.04-template")

    # --- Backend de state Terraform (S3) ---
    # PRODUCTION: Configure S3 backend for remote state storage
    # Create S3 bucket: aws s3api create-bucket --bucket n8n-tf-state --region us-east-1
    # Create DynamoDB table: aws dynamodb create-table --table-name terraform-locks --attribute-definitions AttributeName=LockID,AttributeType=S --key-schema AttributeName=LockID,KeyType=HASH --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 --region us-east-1
    # On stocke un state ISOLÉ par ressource provisionnée :
    #   s3://{tf_state_bucket}/provisioned/{environment}/{resource_id}/terraform.tfstate
    # Isolation par ressource => destroy indépendant, pas de lock partagé.
    tf_state_bucket: str = "n8n-terraform-state"  # Update with your actual S3 bucket name (REQUIRED for AWS)
    tf_state_region: str = "us-east-1"
    tf_lock_table: str = "terraform-locks"  # DynamoDB table for state locking

    # --- Vault (HashiCorp) ---
    # Adresse de l'instance Vault pour récupérer les secrets dynamiques.
    # Si vide, l'intégration Vault est désactivée.
    vault_addr: str = ""
    # Token d'authentification pour Vault.
    # Pour la production, utiliser des méthodes plus robustes comme AppRole.
    vault_token: str = ""
    # Chemin du KV engine v2 pour les credentials AWS.
    # Ex: "secret/data/aws/creds"
    vault_aws_creds_path: str = ""

    # --- Outillage ---
    tf_binary: str = "terraform"
    modules_dir: Path = COMPONENT_ROOT / "terraform" / "modules"
    work_dir: Path = COMPONENT_ROOT / ".work"   # répertoires de travail par job
    # Timeout (s) par commande Terraform : garantit qu'un job ne reste jamais
    # bloqué en "running" indéfiniment (init/plan/apply/destroy).
    tf_timeout_seconds: int = 600

    # --- Garde-fou global ---
    # PRODUCTION ONLY: Set to True for actual infrastructure provisioning
    # DEVELOPMENT: Keep False to only run terraform plan without apply
    # Tant que False, AUCUN `terraform apply/destroy` réel n'est lancé même si
    # dry_run=False : on s'arrête au `plan`. Sécurité par défaut.
    allow_apply: bool = False  # Set to True in production via: export AGENT_ALLOW_APPLY=true


settings = Settings()
