"""Contrat d'interface chatbot -> n8n -> agent.

Ces modèles Pydantic définissent la *frontière validable* entre le langage
naturel (sortie du LLM) et l'exécution cloud. Rien n'est exécuté tant qu'une
requête n'a pas été désérialisée et validée par ce contrat + les guardrails.

La séparation stricte des responsabilités repose sur ce contrat : le chatbot
produit un ProvisionRequest, n8n le relaye sans le modifier, l'agent le valide
et l'exécute.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Cloud(str, Enum):
    """Fournisseur de cloud cible.

    aws : Amazon Web Services (cloud public)
    vsphere : VMware vSphere (datacenter privé / on-premise)
    azure / gcp : faisabilité démontrée, implémentation en itération future.
    """

    aws = "aws"
    vsphere = "vsphere"


class ResourceType(str, Enum):
    """Types de ressources provisionnables.
    Chaque type est associé à un cloud (via le registre _RESOURCE_CLOUD dans
    guardrails.py) et à un module Terraform (via le registre REGISTRY dans
    resources.py).
    """
    # AWS
    s3_bucket = "s3_bucket"        # Stockage objet
    ec2_instance = "ec2_instance"  # Machine virtuelle
    rds_instance = "rds_instance"  # Base de données relationnelle
    eks_cluster = "eks_cluster"    # Cluster Kubernetes managé
    ebs_volume = "ebs_volume"      # Volume persistant
    vpc = "vpc"                    # Réseau complet

    # vSphere
    vsphere_vm = "vsphere_vm"      # VM par clonage de template

class Environment(str, Enum):
    """Environnement logique, impacte les bornes de budget et les tags."""
    dev = "dev"
    prod = "prod"

class JobState(str, Enum):
    """États possibles d'un job de provisioning."""
    pending = "pending"      # Job créé, en attente d'exécution
    running = "running"      # Terraform en cours d'exécution
    succeeded = "succeeded"  # Terminé avec succès (plan ou apply)
    failed = "failed"        # Terminé en erreur


class ProvisionRequest(BaseModel):
    """Charge utile reçue depuis n8n (lui-même alimenté par le chatbot).
    Ce contrat est la pierre angulaire de l'architecture. Il est produit par
    le LLM via tool-use, relayé par n8n, et validé par l'agent avant toute
    exécution.
    Le champ `dry_run` est la clé de voûte de la sécurité : par défaut, toute
    requête est une simulation. Le passage en mode réel (dry_run=false)
    nécessite une confirmation explicite de l'utilisateur (human-in-the-loop)
    et la variable d'environnement AGENT_ALLOW_APPLY=true côté serveur.
    """
    intent: str = Field(
        ...,
        description="Libellé court de l'intention (ex: create_storage, create_database)",
        examples=["create_storage"]
    )
    cloud: Cloud = Field(
        default=Cloud.aws,
        description="Cloud cible, déduit du type de ressource"
    )
    resource_type: ResourceType = Field(
        ...,
        description="Type de ressource à provisionner"
    )
    environment: Environment = Field(
        default=Environment.dev,
        description="Environnement logique (impacte les bornes de budget)"
    )
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="Paramètres spécifiques à la ressource (validés par les guardrails)"
    )
    user_id: str = Field(
        ...,
        description="Identifiant du demandeur (traçabilité, réinjecté dans les tags Terraform)",
        examples=["touba.cisse@orange-sonatel.com"]
    )

    # Sécurité : par défaut on ne fait qu'un `plan` (dry-run). L'`apply` réel
    # exige un opt-in explicite -> human-in-the-loop côté chatbot/n8n.
    dry_run: bool = Field(
        default=True,
        description="True = simulation (terraform plan) ; False = application réelle (terraform apply)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "intent": "create_storage",
                "cloud": "aws",
                "resource_type": "s3_bucket",
                "environment": "dev",
                "params": {
                    "name": "my-test-bucket",
                    "region": "eu-west-1",
                    "versioning": True
                },
                "user_id": "touba.cisse@orange-sonatel.com",
                "dry_run": True
            }
        }


class CostEstimate(BaseModel):
    """Estimation de coût mensuel (stub en v1, à brancher sur les Pricing API)."""

    monthly_usd: float = Field(..., description="Coût mensuel estimé en dollars")
    note: str = Field(
        default="",
        description="Note explicative (ex: type d'instance, région, options)"
    )


class JobStatus(BaseModel):
    """Réponse de l'agent. n8n poll cet objet via GET /v1/jobs/{job_id}.

    Contient toutes les informations nécessaires pour suivre l'avancement
    d'un job de provisioning et afficher le résultat à l'utilisateur.
    """

    job_id: str = Field(..., description="Identifiant unique du job")
    state: JobState = Field(..., description="État courant du job")
    resource_type: ResourceType = Field(..., description="Type de ressource provisionnée")
    resource_id: str = Field(..., description="Identifiant déterministe de la ressource (clé d'état)")
    dry_run: bool = Field(..., description="True si c'était une simulation")
    outputs: dict[str, Any] = Field(
        default_factory=dict,
        description="Sorties Terraform (ex: instance_id, endpoint, etc.)"
    )
    cost_estimate: Optional[CostEstimate] = Field(
        default=None,
        description="Estimation de coût mensuel (si disponible)"
    )
    error: Optional[str] = Field(
        default=None,
        description="Message d'erreur si le job a échoué"
    )
    logs_tail: list[str] = Field(
        default_factory=list,
        description="Dernières lignes des logs Terraform (debug)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "job-abc123",
                "state": "succeeded",
                "resource_type": "s3_bucket",
                "resource_id": "s3-my-test-bucket",
                "dry_run": False,
                "outputs": {
                    "bucket_arn": "arn:aws:s3:::my-test-bucket",
                    "bucket_region": "eu-west-1"
                },
                "cost_estimate": {
                    "monthly_usd": 0.02,
                    "note": "bucket vide; coût réel selon stockage/requêtes"
                },
                "error": None,
                "logs_tail": [
                    "Terraform apply completed successfully",
                    "Apply complete! Resources: 4 added, 0 changed, 0 destroyed."
                ]
            }
        }