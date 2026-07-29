"""Intégration HashiCorp Vault pour récupérer les credentials cloud."""

import logging
from typing import Dict, Optional

import hvac
from app.config import settings

logger = logging.getLogger(__name__)

def get_vault_client() -> Optional[hvac.Client]:
    """Retourne un client Vault configuré et authentifié si Vault est activé."""
    if not settings.vault_addr or not settings.vault_token:
        return None

    try:
        client = hvac.Client(url=settings.vault_addr, token=settings.vault_token)
        if not client.is_authenticated():
            logger.error("Vault client failed to authenticate with provided token.")
            return None
        return client
    except Exception as e:
        logger.error(f"Error connecting to Vault: {e}")
        return None

def get_aws_credentials_from_vault() -> Dict[str, str]:
    """
    Récupère les variables d'environnement AWS (Access Key, Secret Key, Session Token)
    depuis Vault.
    Retourne un dictionnaire vide si Vault n'est pas configuré.
    """
    client = get_vault_client()
    if not client or not settings.vault_aws_creds_path:
        return {}

    try:
        path = settings.vault_aws_creds_path
        mount_point = "secret"
        if path.startswith("secret/data/"):
            path = path[12:]
        elif path.startswith("secret/"):
            path = path[7:]
            
        read_response = client.secrets.kv.v2.read_secret_version(
            path=path,
            mount_point=mount_point
        )
        
        data = read_response.get("data", {}).get("data", {})
        
        env_vars = {}
        if "AWS_ACCESS_KEY_ID" in data:
            env_vars["AWS_ACCESS_KEY_ID"] = data["AWS_ACCESS_KEY_ID"]
        elif "access_key" in data:
            env_vars["AWS_ACCESS_KEY_ID"] = data["access_key"]
            
        if "AWS_SECRET_ACCESS_KEY" in data:
            env_vars["AWS_SECRET_ACCESS_KEY"] = data["AWS_SECRET_ACCESS_KEY"]
        elif "secret_key" in data:
            env_vars["AWS_SECRET_ACCESS_KEY"] = data["secret_key"]
            
        if "AWS_SESSION_TOKEN" in data:
            env_vars["AWS_SESSION_TOKEN"] = data["AWS_SESSION_TOKEN"]
        elif "security_token" in data:
            env_vars["AWS_SESSION_TOKEN"] = data["security_token"]
            
        if env_vars:
            logger.info("AWS credentials successfully retrieved from Vault.")
            
        return env_vars
        
    except Exception as e:
        logger.error(f"Failed to read AWS credentials from Vault: {e}")
        return {}
