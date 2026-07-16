"""Garde-fous appliqués CÔTÉ SERVEUR.

Principe de sécurité : on ne fait jamais confiance à la sortie du LLM / chatbot.
Toute requête passe ici avant toute exécution. Régions, types de ressources,
nommage et bornes de coût sont validés de manière déterministe.
"""

from __future__ import annotations

import re
from ipaddress import ip_network

from .schemas import Cloud, Environment, ProvisionRequest, ResourceType

# Allowlists explicites. Tout ce qui n'est pas listé est refusé.
ALLOWED_REGIONS: set[str] = {"us-east-1", "us-west-2", "eu-west-1", "eu-west-3"}

ALLOWED_RESOURCE_TYPES: set[ResourceType] = {
    ResourceType.s3_bucket,
    ResourceType.ec2_instance,
    ResourceType.vsphere_vm,
    ResourceType.rds_instance,
    ResourceType.eks_cluster,
    ResourceType.ebs_volume,
    ResourceType.vpc,
}

# Chaque type de ressource appartient à un cloud : on refuse les incohérences
_RESOURCE_CLOUD: dict[ResourceType, Cloud] = {
    ResourceType.s3_bucket: Cloud.aws,
    ResourceType.ec2_instance: Cloud.aws,
    ResourceType.vsphere_vm: Cloud.vsphere,
    ResourceType.rds_instance: Cloud.aws,
    ResourceType.eks_cluster: Cloud.aws,
    ResourceType.ebs_volume: Cloud.aws,
    ResourceType.vpc: Cloud.aws,
}

# Bornes pour vSphere VM
VSPHERE_CPU_RANGE = (1, 8)
VSPHERE_MEMORY_MB_RANGE = (512, 32768)
VSPHERE_DISK_GB_RANGE = (10, 500)

# Types d'instance EC2 autorisés
ALLOWED_INSTANCE_TYPES: set[str] = {"t3.micro", "t3.small", "t3.medium"}
MAX_EC2_COUNT = 5

# Types de classe RDS autorisés
ALLOWED_RDS_CLASSES: set[str] = {"db.t3.micro", "db.t3.small", "db.t3.medium", "db.t4g.micro"}
ALLOWED_RDS_ENGINES: set[str] = {"postgres", "mysql", "mariadb"}
RDS_MIN_ALLOCATED_STORAGE = 20
RDS_MAX_ALLOCATED_STORAGE = 16384
RDS_MAX_BACKUP_RETENTION = 35

# Types de volume EBS autorisés
ALLOWED_EBS_TYPES: set[str] = {"gp2", "gp3", "io1", "io2", "st1", "sc1"}
EBS_MIN_SIZE_GB = 1
EBS_MAX_SIZE_GB = 16384
EBS_MAX_IOPS = 64000

# Versions Kubernetes autorisées pour EKS
ALLOWED_K8S_VERSIONS: set[str] = {"1.29", "1.30"}
EKS_MIN_NODE_COUNT = 1
EKS_MAX_NODE_COUNT = 100
EKS_ALLOWED_INSTANCE_TYPES: set[str] = {"t3.medium", "t3.large", "m5.large"}

# VPC : le CIDR du VPC doit être STRICTEMENT inclus dans une plage privée
# RFC 1918 (on interdit d'allouer une plage privée entière, ex: 10.0.0.0/8) et
# respecter les bornes de masque imposées par AWS (/16 à /28).
RFC1918_RANGES = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
VPC_MIN_PREFIXLEN = 16
VPC_MAX_PREFIXLEN = 28
VPC_MIN_PUBLIC_SUBNETS = 1
VPC_MAX_PUBLIC_SUBNETS = 3
VPC_MIN_PRIVATE_SUBNETS = 0
VPC_MAX_PRIVATE_SUBNETS = 3

# Bornes de coût mensuel (USD)
MAX_MONTHLY_USD_DEV = 50.0
MAX_MONTHLY_USD_PROD = 500.0

# Expressions régulières de nommage
_S3_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
_EC2_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$")
_RDS_IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9-]{0,62}[a-z0-9]$")
_EKS_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,100}$")
_EBS_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$")
_VPC_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$")
_SUBNET_CIDR_RE = re.compile(r"^(\d{1,3}\.){3}\d{1,3}/\d{1,2}$")


class GuardrailViolation(Exception):
    """Levée quand une requête viole une règle. Mappée en HTTP 422."""

    def __init__(self, reasons: list[str]):
        self.reasons = reasons
        super().__init__("; ".join(reasons))


# --- Anciens validateurs ---

def _validate_s3_params(params: dict, reasons: list[str]) -> None:
    name = params.get("name")
    if not name or not isinstance(name, str):
        reasons.append("params.name requis (nom du bucket S3)")
    elif not _S3_NAME_RE.match(name):
        reasons.append(
            f"nom de bucket invalide: {name!r} (3-63 car., minuscules/chiffres/'-', conforme DNS)"
        )
    versioning = params.get("versioning", False)
    if not isinstance(versioning, bool):
        reasons.append("params.versioning doit être un booléen")


def _validate_ec2_params(params: dict, reasons: list[str]) -> None:
    name = params.get("name")
    if not name or not isinstance(name, str):
        reasons.append("params.name requis (nom logique du déploiement EC2)")
    elif not _EC2_NAME_RE.match(name):
        reasons.append(f"nom EC2 invalide: {name!r} (3-40 car., minuscules/chiffres/'-')")

    itype = params.get("instance_type")
    if itype not in ALLOWED_INSTANCE_TYPES:
        reasons.append(
            f"instance_type {itype!r} non autorisé (autorisés: {sorted(ALLOWED_INSTANCE_TYPES)})"
        )

    count = params.get("count", 1)
    if not isinstance(count, int) or isinstance(count, bool):
        reasons.append("params.count doit être un entier")
    elif not (1 <= count <= MAX_EC2_COUNT):
        reasons.append(f"count hors bornes: {count} (autorisé: 1 à {MAX_EC2_COUNT})")

def _validate_vsphere_params(params: dict, reasons: list[str]) -> None:
    name = params.get("name")
    if not name or not isinstance(name, str):
        reasons.append("params.name requis (nom de la VM)")
    elif not _EC2_NAME_RE.match(name):
        reasons.append(f"nom de VM invalide: {name!r} (3-40 car., minuscules/chiffres/'-')")

    def _check_range(key, rng, default):
        val = params.get(key, default)
        if not isinstance(val, int) or isinstance(val, bool):
            reasons.append(f"params.{key} doit être un entier")
        elif not (rng[0] <= val <= rng[1]):
            reasons.append(f"{key} hors bornes: {val} (autorisé: {rng[0]} à {rng[1]})")

    _check_range("num_cpus", VSPHERE_CPU_RANGE, 2)
    _check_range("memory_mb", VSPHERE_MEMORY_MB_RANGE, 4096)
    _check_range("disk_gb", VSPHERE_DISK_GB_RANGE, 40)

# ---  Validateurs pour RDS, EKS, EBS, VPC ---

def _validate_rds_params(params: dict, reasons: list[str]) -> None:
    identifier = params.get("identifier")
    if not identifier or not isinstance(identifier, str):
        reasons.append("params.identifier requis (identifiant RDS)")
    elif not _RDS_IDENTIFIER_RE.match(identifier):
        reasons.append(f"identifiant RDS invalide: {identifier!r} (1-63 car., lettres/chiffres/tirets, commence par lettre)")

    engine = params.get("engine", "postgres")
    if engine not in ALLOWED_RDS_ENGINES:
        reasons.append(f"engine {engine!r} non autorisé (autorisés: {sorted(ALLOWED_RDS_ENGINES)})")

    instance_class = params.get("instance_class")
    if instance_class not in ALLOWED_RDS_CLASSES:
        reasons.append(f"instance_class {instance_class!r} non autorisée (autorisées: {sorted(ALLOWED_RDS_CLASSES)})")

    allocated_storage = params.get("allocated_storage", 20)
    if not isinstance(allocated_storage, int) or isinstance(allocated_storage, bool):
        reasons.append("params.allocated_storage doit être un entier")
    elif not (RDS_MIN_ALLOCATED_STORAGE <= allocated_storage <= RDS_MAX_ALLOCATED_STORAGE):
        reasons.append(f"allocated_storage hors bornes: {allocated_storage} (min {RDS_MIN_ALLOCATED_STORAGE}, max {RDS_MAX_ALLOCATED_STORAGE})")

    backup_retention = params.get("backup_retention_period", 7)
    if not isinstance(backup_retention, int) or backup_retention < 0 or backup_retention > RDS_MAX_BACKUP_RETENTION:
        reasons.append(f"backup_retention_period invalide: {backup_retention} (0-{RDS_MAX_BACKUP_RETENTION})")

    # Vérification de la présence de subnet_ids (obligatoire)
    subnet_ids = params.get("subnet_ids")
    if not subnet_ids or not isinstance(subnet_ids, list) or len(subnet_ids) < 2:
        reasons.append("params.subnet_ids requis avec au moins 2 sous-réseaux pour RDS")


def _validate_eks_params(params: dict, reasons: list[str]) -> None:
    cluster_name = params.get("cluster_name")
    if not cluster_name or not isinstance(cluster_name, str):
        reasons.append("params.cluster_name requis")
    elif not _EKS_NAME_RE.match(cluster_name):
        reasons.append(f"nom de cluster EKS invalide: {cluster_name!r} (max 100 car., lettres/chiffres/tirets)")

    k8s_version = params.get("kubernetes_version", "1.29")
    if k8s_version not in ALLOWED_K8S_VERSIONS:
        reasons.append(f"kubernetes_version {k8s_version!r} non autorisée (autorisées: {sorted(ALLOWED_K8S_VERSIONS)})")

    subnet_ids = params.get("subnet_ids")
    if not subnet_ids or not isinstance(subnet_ids, list) or len(subnet_ids) < 2:
        reasons.append("params.subnet_ids requis avec au moins 2 sous-réseaux pour EKS")

    create_node_group = params.get("create_node_group", False)
    if create_node_group:
        node_instance_types = params.get("node_instance_types", ["t3.medium"])
        if not isinstance(node_instance_types, list) or not node_instance_types:
            reasons.append("params.node_instance_types doit être une liste non vide")
        else:
            for itype in node_instance_types:
                if itype not in EKS_ALLOWED_INSTANCE_TYPES:
                    reasons.append(f"type d'instance de node {itype!r} non autorisé (autorisés: {sorted(EKS_ALLOWED_INSTANCE_TYPES)})")

        node_desired = params.get("node_desired_size", 2)
        node_min = params.get("node_min_size", 1)
        node_max = params.get("node_max_size", 3)
        if not (isinstance(node_desired, int) and isinstance(node_min, int) and isinstance(node_max, int)):
            reasons.append("node_desired_size, node_min_size, node_max_size doivent être des entiers")
        else:
            if not (EKS_MIN_NODE_COUNT <= node_desired <= EKS_MAX_NODE_COUNT):
                reasons.append(f"node_desired_size hors bornes: {node_desired} (1-100)")
            if node_min < 0 or node_min > node_desired:
                reasons.append(f"node_min_size {node_min} ne peut être supérieur à desired {node_desired}")
            if node_max < node_desired:
                reasons.append(f"node_max_size {node_max} ne peut être inférieur à desired {node_desired}")


def _validate_ebs_params(params: dict, reasons: list[str]) -> None:
    name = params.get("name")
    if not name or not isinstance(name, str):
        reasons.append("params.name requis")
    elif not _EBS_NAME_RE.match(name):
        reasons.append(f"nom de volume EBS invalide: {name!r} (3-63 car., minuscules/chiffres/'-')")

    az = params.get("availability_zone")
    if not az or not isinstance(az, str) or not az.startswith(("us-", "eu-", "ap-", "sa-", "ca-", "cn-")):
        reasons.append(f"availability_zone invalide: {az!r} (doit être une zone AWS valide)")

    size = params.get("size_gb", 10)
    if not isinstance(size, int) or isinstance(size, bool):
        reasons.append("params.size_gb doit être un entier")
    elif not (EBS_MIN_SIZE_GB <= size <= EBS_MAX_SIZE_GB):
        reasons.append(f"size_gb hors bornes: {size} (min {EBS_MIN_SIZE_GB}, max {EBS_MAX_SIZE_GB})")

    vol_type = params.get("volume_type", "gp3")
    if vol_type not in ALLOWED_EBS_TYPES:
        reasons.append(f"volume_type {vol_type!r} non autorisé (autorisés: {sorted(ALLOWED_EBS_TYPES)})")

    # IOPS check pour io1/io2
    if vol_type in ("io1", "io2"):
        iops = params.get("iops")
        if not isinstance(iops, int) or iops < 100 or iops > EBS_MAX_IOPS:
            reasons.append(f"iops requis pour {vol_type} (100-{EBS_MAX_IOPS})")


def _validate_vpc_params(params: dict, reasons: list[str]) -> None:
    name = params.get("name")
    if not name or not isinstance(name, str):
        reasons.append("params.name requis")
    elif not _VPC_NAME_RE.match(name):
        reasons.append(f"nom de VPC invalide: {name!r} (3-63 car., minuscules/chiffres/'-')")

    cidr = params.get("cidr_block")
    if not isinstance(cidr, str) or cidr not in ALLOWED_VPC_CIDRS:
        reasons.append(f"cidr_block {cidr!r} non autorisé (autorisés: {sorted(ALLOWED_VPC_CIDRS)})")

    public_cidrs = params.get("public_subnet_cidrs", [])
    if not isinstance(public_cidrs, list) or not (VPC_MIN_PUBLIC_SUBNETS <= len(public_cidrs) <= VPC_MAX_PUBLIC_SUBNETS):
        reasons.append(f"public_subnet_cidrs doit être une liste de {VPC_MIN_PUBLIC_SUBNETS} à {VPC_MAX_PUBLIC_SUBNETS} éléments")
    else:
        for c in public_cidrs:
            if not _SUBNET_CIDR_RE.match(c):
                reasons.append(f"CIDR public invalide: {c}")
            else:
                try:
                    net = ip_network(c, strict=False)
                    if not net.subnet_of(ip_network(cidr)):
                        reasons.append(f"le CIDR public {c} n'est pas un sous-réseau du VPC {cidr}")
                except ValueError:
                    reasons.append(f"CIDR public {c} mal formé")

    private_cidrs = params.get("private_subnet_cidrs", [])
    if not isinstance(private_cidrs, list) or not (VPC_MIN_PRIVATE_SUBNETS <= len(private_cidrs) <= VPC_MAX_PRIVATE_SUBNETS):
        reasons.append(f"private_subnet_cidrs doit être une liste de {VPC_MIN_PRIVATE_SUBNETS} à {VPC_MAX_PRIVATE_SUBNETS} éléments")
    else:
        for c in private_cidrs:
            if not _SUBNET_CIDR_RE.match(c):
                reasons.append(f"CIDR privé invalide: {c}")
            else:
                try:
                    net = ip_network(c, strict=False)
                    if not net.subnet_of(ip_network(cidr)):
                        reasons.append(f"le CIDR privé {c} n'est pas un sous-réseau du VPC {cidr}")
                except ValueError:
                    reasons.append(f"CIDR privé {c} mal formé")

    zones = params.get("availability_zones", [])
    if not zones or not isinstance(zones, list) or len(zones) < 2:
        reasons.append("availability_zones doit contenir au moins 2 zones")

    create_igw = params.get("create_igw", True)
    if not isinstance(create_igw, bool):
        reasons.append("create_igw doit être un booléen")


_PARAM_VALIDATORS = {
    ResourceType.s3_bucket: _validate_s3_params,
    ResourceType.ec2_instance: _validate_ec2_params,
    ResourceType.vsphere_vm: _validate_vsphere_params,
    ResourceType.rds_instance: _validate_rds_params,
    ResourceType.eks_cluster: _validate_eks_params,
    ResourceType.ebs_volume: _validate_ebs_params,
    ResourceType.vpc: _validate_vpc_params,
}


def validate(req: ProvisionRequest) -> None:
    """Valide une requête. Lève GuardrailViolation si une règle est violée."""
    reasons: list[str] = []

    if req.resource_type not in ALLOWED_RESOURCE_TYPES:
        reasons.append(
            f"resource_type {req.resource_type.value!r} non autorisé "
            f"(autorisés: {sorted(t.value for t in ALLOWED_RESOURCE_TYPES)})"
        )

    # Cohérence cloud <-> ressource
    expected_cloud = _RESOURCE_CLOUD.get(req.resource_type)
    if expected_cloud is not None and req.cloud != expected_cloud:
        reasons.append(
            f"{req.resource_type.value!r} requiert cloud={expected_cloud.value!r} "
            f"(reçu: {req.cloud.value!r})"
        )

    # Validation de la région pour AWS
    if req.cloud == Cloud.aws:
        region = req.params.get("region", "")
        if region and region not in ALLOWED_REGIONS:
            reasons.append(
                f"région {region!r} non autorisée (autorisées: {sorted(ALLOWED_REGIONS)})"
            )

    # Validation spécifique au type de ressource
    validator = _PARAM_VALIDATORS.get(req.resource_type)
    if validator:
        validator(req.params, reasons)

    if reasons:
        raise GuardrailViolation(reasons)


def cost_within_budget(monthly_usd: float, environment: Environment) -> bool:
    cap = MAX_MONTHLY_USD_PROD if environment == Environment.prod else MAX_MONTHLY_USD_DEV
    return monthly_usd <= cap