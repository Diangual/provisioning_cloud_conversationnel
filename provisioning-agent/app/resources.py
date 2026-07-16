"""Registre des ressources provisionnables.

Chaque type de ressource déclare :
  - le module Terraform versionné à instancier ;
  - comment construire les variables Terraform à partir des params validés ;
  - une estimation de coût mensuel (stub en v1, à brancher sur AWS Pricing API).

Ajouter une ressource = ajouter une entrée ici + un module sous terraform/modules/.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .config import settings
from .schemas import CostEstimate, Environment, ProvisionRequest, ResourceType


@dataclass(frozen=True)
class ResourceSpec:
    module_name: str
    build_vars: Callable[[ProvisionRequest], dict[str, Any]]
    estimate_cost: Callable[[ProvisionRequest], CostEstimate]
    derive_id: Callable[[ProvisionRequest], str]


# --- S3 bucket -------------------------------------------------------------

def _s3_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "name": p["name"],
        "region": p.get("region", settings.aws_region),
        "versioning": bool(p.get("versioning", False)),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _s3_cost(req: ProvisionRequest) -> CostEstimate:
    return CostEstimate(monthly_usd=0.02, note="bucket vide; coût réel selon stockage/requêtes")


def _s3_id(req: ProvisionRequest) -> str:
    return f"s3-{req.params['name']}"


# --- EC2 instance ----------------------------------------------------------

_EC2_MONTHLY_USD = {"t3.micro": 7.6, "t3.small": 15.2, "t3.medium": 30.4}


def _ec2_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "name": p["name"],
        "region": p.get("region", settings.aws_region),
        "instance_type": p["instance_type"],
        "instance_count": int(p.get("count", 1)),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _ec2_cost(req: ProvisionRequest) -> CostEstimate:
    p = req.params
    unit = _EC2_MONTHLY_USD.get(p.get("instance_type", ""), 30.0)
    count = int(p.get("count", 1))
    total = round(unit * count, 2)
    return CostEstimate(
        monthly_usd=total,
        note=f"{count} x {p.get('instance_type')} on-demand (~730h/mois) ; hors stockage/réseau",
    )


def _ec2_id(req: ProvisionRequest) -> str:
    return f"ec2-{req.params['name']}"


# --- vSphere VM ------------------------------------------------------------

def _vsphere_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "name": p["name"],
        "num_cpus": int(p.get("num_cpus", 2)),
        "memory_mb": int(p.get("memory_mb", 4096)),
        "disk_gb": int(p.get("disk_gb", 40)),
        "datacenter": p.get("datacenter", settings.vsphere_datacenter),
        "datastore": p.get("datastore", settings.vsphere_datastore),
        "resource_pool": p.get("resource_pool", settings.vsphere_resource_pool),
        "network": p.get("network", settings.vsphere_network),
        "template": p.get("template", settings.vsphere_template),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _vsphere_cost(req: ProvisionRequest) -> CostEstimate:
    p = req.params
    cpus = int(p.get("num_cpus", 2))
    gb = int(p.get("memory_mb", 4096)) / 1024
    monthly = round(cpus * 5.0 + gb * 2.5, 2)
    return CostEstimate(monthly_usd=monthly, note="on-premise ; chargeback indicatif (CPU/RAM)")


def _vsphere_id(req: ProvisionRequest) -> str:
    return f"vsphere-{req.params['name']}"


# --- RDS instance ----------------------------------------------------------

_RDS_MONTHLY_USD = {
    "db.t3.micro": 12.0,
    "db.t3.small": 24.0,
    "db.t3.medium": 48.0,
    "db.t4g.micro": 11.0,
}


def _rds_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "identifier": p["identifier"],
        "engine": p.get("engine", "postgres"),
        "engine_version": p.get("engine_version", "15.3"),
        "instance_class": p["instance_class"],
        "db_name": p["db_name"],
        "username": p.get("username"),
        "password": p.get("password"),
        "subnet_ids": p.get("subnet_ids", []),
        "vpc_security_group_ids": p.get("security_group_ids", []),
        "allocated_storage": int(p.get("allocated_storage", 20)),
        "max_allocated_storage": int(p.get("max_allocated_storage", 100)),
        "storage_encrypted": bool(p.get("storage_encrypted", True)),
        "multi_az": bool(p.get("multi_az", False)),
        "publicly_accessible": bool(p.get("publicly_accessible", False)),
        "deletion_protection": bool(p.get("deletion_protection", True)),
        "backup_retention_period": int(p.get("backup_retention_period", 7)),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _rds_cost(req: ProvisionRequest) -> CostEstimate:
    p = req.params
    instance_class = p.get("instance_class", "db.t3.micro")
    unit = _RDS_MONTHLY_USD.get(instance_class, 30.0)
    factor = 2 if p.get("multi_az", False) else 1
    total = round(unit * factor, 2)
    note = f"{instance_class} on-demand, {p.get('engine', 'postgres')}"
    if p.get("multi_az"):
        note += ", multi-AZ"
    return CostEstimate(monthly_usd=total, note=note)


def _rds_id(req: ProvisionRequest) -> str:
    return f"rds-{req.params['identifier']}"


# --- EKS cluster -----------------------------------------------------------

def _eks_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "cluster_name": p["cluster_name"],
        "kubernetes_version": p.get("kubernetes_version", "1.29"),
        "subnet_ids": p["subnet_ids"],
        "security_group_ids": p.get("security_group_ids", []),
        "endpoint_private_access": p.get("endpoint_private_access", True),
        "endpoint_public_access": p.get("endpoint_public_access", False),
        "create_node_group": p.get("create_node_group", False),
        "node_instance_types": p.get("node_instance_types", ["t3.medium"]),
        "node_desired_size": p.get("node_desired_size", 2),
        "node_min_size": p.get("node_min_size", 1),
        "node_max_size": p.get("node_max_size", 3),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _eks_cost(req: ProvisionRequest) -> CostEstimate:
    p = req.params
    node_count = p.get("node_desired_size", 2)
    instance_type = p.get("node_instance_types", ["t3.medium"])[0]
    unit = _EC2_MONTHLY_USD.get(instance_type, 30.0)
    total = round(node_count * unit, 2)
    return CostEstimate(monthly_usd=total, note=f"Cluster EKS + {node_count} x {instance_type} nodes")


def _eks_id(req: ProvisionRequest) -> str:
    return f"eks-{req.params['cluster_name']}"


# --- EBS volume -----------------------------------------------------------

def _ebs_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "name": p["name"],
        "availability_zone": p["availability_zone"],
        "size_gb": p.get("size_gb", 10),
        "volume_type": p.get("volume_type", "gp3"),
        "encrypted": p.get("encrypted", True),
        "iops": p.get("iops"),
        "throughput": p.get("throughput"),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _ebs_cost(req: ProvisionRequest) -> CostEstimate:
    size = req.params.get("size_gb", 10)
    vol_type = req.params.get("volume_type", "gp3")
    if vol_type == "gp3":
        monthly = size * 0.08
    elif vol_type == "io1":
        iops = req.params.get("iops", 100)
        monthly = size * 0.125 + iops * 0.0005
    else:
        monthly = size * 0.05
    return CostEstimate(monthly_usd=round(monthly, 2), note=f"{vol_type}, {size} Go")


def _ebs_id(req: ProvisionRequest) -> str:
    return f"ebs-{req.params['name']}"


# --- VPC -------------------------------------------------------------------

def _vpc_vars(req: ProvisionRequest) -> dict[str, Any]:
    p = req.params
    return {
        "name": p["name"],
        "cidr_block": p["cidr_block"],
        "public_subnet_cidrs": p["public_subnet_cidrs"],
        "private_subnet_cidrs": p["private_subnet_cidrs"],
        "availability_zones": p["availability_zones"],
        "create_igw": p.get("create_igw", True),
        "environment": req.environment.value,
        "requester": req.user_id,
    }


def _vpc_cost(req: ProvisionRequest) -> CostEstimate:
    return CostEstimate(monthly_usd=0.0, note="VPC gratuit (ressources internes non incluses)")


def _vpc_id(req: ProvisionRequest) -> str:
    return f"vpc-{req.params['name']}"


# --- Registre complet -------------------------------------------------------

REGISTRY: dict[ResourceType, ResourceSpec] = {
    ResourceType.s3_bucket: ResourceSpec(
        module_name="s3-bucket",
        build_vars=_s3_vars,
        estimate_cost=_s3_cost,
        derive_id=_s3_id,
    ),
    ResourceType.ec2_instance: ResourceSpec(
        module_name="ec2-instance",
        build_vars=_ec2_vars,
        estimate_cost=_ec2_cost,
        derive_id=_ec2_id,
    ),
    ResourceType.vsphere_vm: ResourceSpec(
        module_name="vsphere-vm",
        build_vars=_vsphere_vars,
        estimate_cost=_vsphere_cost,
        derive_id=_vsphere_id,
    ),
    ResourceType.rds_instance: ResourceSpec(
        module_name="rds-instance",
        build_vars=_rds_vars,
        estimate_cost=_rds_cost,
        derive_id=_rds_id,
    ),
    ResourceType.eks_cluster: ResourceSpec(
        module_name="eks-cluster",
        build_vars=_eks_vars,
        estimate_cost=_eks_cost,
        derive_id=_eks_id,
    ),
    ResourceType.ebs_volume: ResourceSpec(
        module_name="ebs-volume",
        build_vars=_ebs_vars,
        estimate_cost=_ebs_cost,
        derive_id=_ebs_id,
    ),
    ResourceType.vpc: ResourceSpec(
        module_name="vpc",
        build_vars=_vpc_vars,
        estimate_cost=_vpc_cost,
        derive_id=_vpc_id,
    ),
}


def get_spec(resource_type: ResourceType) -> ResourceSpec:
    spec = REGISTRY.get(resource_type)
    if spec is None:
        raise KeyError(f"resource_type non supporté: {resource_type.value}")
    return spec


def state_key(environment: Environment, resource_id: str) -> str:
    """Clé S3 du state — isolée par ressource."""
    return f"provisioned/{environment.value}/{resource_id}/terraform.tfstate"