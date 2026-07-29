"""Configuration du chatbot (préfixe CHATBOT_).

Support pour Mistral et Claude. Le modèle utilisé est déterminé par la variable
CHATBOT_MODEL_PROVIDER. Par défaut, Mistral est utilisé.

Pour Mistral : la clé API est lue depuis MISTRAL_API_KEY (environnement).
Pour Claude : la clé API est lue depuis ANTHROPIC_API_KEY (environnement).
"""

from __future__ import annotations

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Charge .env dans os.environ AVANT toute construction du client.
# pydantic-settings ne lit le .env que pour les variables CHATBOT_*.
load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CHATBOT_", extra="ignore")

    # --- Choix du fournisseur de LLM ---
    # "mistral" (défaut) ou "claude" ou Qwen3 pour un LLM local avec Ollama
    model_provider: str = "mistral"

    # --- Paramètres communs ---
    max_tokens: int = 524288  # 512k tokens, pour gérer de longs contextes (ex: historiques de conversation)
    temperature: float = 0.1  # Bas pour une extraction structurée fiable
    request_timeout: float = 120.0

    # --- Paramètres Mistral ---
    # Modèle Mistral : "mistral-small-latest", "mistral-large-latest", "open-mistral-7b"
    model_mistral: str = "mistral-small-latest"
    # La clé API Mistral est lue depuis MISTRAL_API_KEY (environnement)
    # Elle n'est PAS gérée ici : le SDK Mistral lit MISTRAL_API_KEY directement.

    # --- Paramètres Claude (pour compatibilité) ---
    # Modèle Claude : "claude-3-5-sonnet-20241022", "claude-opus-4-8"
    model_claude: str = "claude-opus-4-8"
    effort: str = "low"  # extraction conversationnelle légère -> low
    # La clé API Anthropic est lue depuis ANTHROPIC_API_KEY (environnement)

    # --- Dispatch ---
    # URL où la requête complète (ProvisionRequest) est POSTée.
    # PRODUCTION: Set to your actual n8n webhook URL
    # Examples:
    #   https://n8n.example.com/webhook/provision (production n8n)
    #   http://localhost:5678/webhook/provision (local development)
    # Configure via environment variable: export CHATBOT_DISPATCH_URL="https://n8n.example.com/webhook/provision"
    dispatch_url: str = "http://localhost:5678/webhook/provision"  # REQUIRED: Set via environment variable for production

    # Identité par défaut associée aux requêtes (en prod : issue de l'auth utilisateur).
    default_user_id: str = "chatbot@local"


settings = Settings()


def get_model() -> str:
    """Retourne le modèle à utiliser en fonction du provider configuré."""
    if settings.model_provider == "mistral":
        return settings.model_mistral
    elif settings.model_provider == "claude":
        return settings.model_claude
    else:
        raise ValueError(f"Provider non supporté: {settings.model_provider}")