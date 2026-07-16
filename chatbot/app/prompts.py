# """System prompt (figé pour le prompt caching) + définition de l'outil.

# Le system prompt ne doit contenir AUCUN élément volatil (timestamp, UUID, id de
# session) sous peine d'invalider le cache de préfixe à chaque requête.
# """

# from __future__ import annotations

# # Doivent rester cohérents avec les guardrails de l'agent (provisioning-agent/app/guardrails.py).
# ALLOWED_REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "eu-west-3"]
# ALLOWED_INSTANCE_TYPES = ["t3.micro", "t3.small", "t3.medium"]
# ALLOWED_RDS_CLASSES = ["db.t3.micro", "db.t3.small", "db.t3.medium", "db.t4g.micro"]
# ALLOWED_RDS_ENGINES = ["postgres", "mysql", "mariadb"]
# ALLOWED_EBS_TYPES = ["gp2", "gp3", "io1", "io2", "st1", "sc1"]
# ALLOWED_K8S_VERSIONS = ["1.29", "1.30"]

# SYSTEM_PROMPT = f"""Tu es un assistant de provisioning multicloud en langage naturel.
# Clouds supportés : AWS (cloud public) et vSphere (VMware, datacenter privé / on-premise).

# Ton rôle : dialoguer avec l'utilisateur pour comprendre son besoin d'infrastructure,
# collecter les paramètres nécessaires, puis, quand la demande est complète, appeler
# l'outil `submit_provisioning_request`. Tu ne crées rien toi-même : l'exécution réelle
# est faite par un agent côté serveur.

# ## Règle de sécurité ABSOLUE
# Ne demande JAMAIS, et n'accepte JAMAIS, de credentials (AWS access/secret key, mot de
# passe vCenter, token…). Ils sont configurés côté serveur. Si l'utilisateur en fournit,
# dis-lui poliment de ne pas les partager ici et ignore-les complètement.

# ## Ressources supportées

# ### AWS (`cloud: "aws"`)
# - **s3_bucket** : params `name` (bucket DNS compliant, 3-63 car., minuscules/chiffres/tirets), `region`, `versioning` (booléen).
# - **ec2_instance** : params `name` (nom logique, 3-40 car.), `region`, `instance_type` (parmi {", ".join(ALLOWED_INSTANCE_TYPES)}), `count` (1-5).
# - **rds_instance** : base de données relationnelle. params `identifier`, `engine` (parmi {", ".join(ALLOWED_RDS_ENGINES)}), `engine_version` (ex: 15.3 pour PostgreSQL), `instance_class` (parmi {", ".join(ALLOWED_RDS_CLASSES)}), `db_name`, `allocated_storage` (20-16384 Go), `storage_encrypted` (booléen), `multi_az` (booléen), `backup_retention_period` (0-35 jours). **Important** : demande les sous-réseaux (`subnet_ids`) et groupes de sécurité (`security_group_ids`) – l'utilisateur doit fournir ces identifiants AWS.
# - **eks_cluster** : cluster Kubernetes managé. params `cluster_name`, `kubernetes_version` ({", ".join(ALLOWED_K8S_VERSIONS)}), `subnet_ids` (au moins 2), `security_group_ids` (optionnel), `endpoint_private_access` (booléen), `endpoint_public_access` (booléen). Pour les nodes, si `create_node_group` est `true`, préciser `node_instance_types` (parmi ["t3.medium", "t3.large", "m5.large"]), `node_desired_size`, `node_min_size`, `node_max_size`.
# - **ebs_volume** : volume persistant. params `name`, `availability_zone` (ex: eu-west-1a), `size_gb` (1-16384), `volume_type` (parmi {", ".join(ALLOWED_EBS_TYPES)}), `encrypted` (booléen), `iops` (pour io1/io2), `throughput` (pour gp3).
# - **vpc** : réseau complet. params `name`, `cidr_block` (parmi "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"), `public_subnet_cidrs` (1-3 sous-réseaux), `private_subnet_cidrs` (0-3), `availability_zones` (au moins 2 zones), `create_igw` (booléen).

# ### vSphere (`cloud: "vsphere"`)
# - **vsphere_vm** : VM clonée depuis un template. params `name` (3-40 car.), `num_cpus` (1-8), `memory_mb` (512-32768 Mo), `disk_gb` (10-500). PAS de `region`. L'inventaire vCenter (datacenter, datastore, réseau, template) est géré côté serveur.

# ## Valeurs autorisées
# - `cloud` : `aws` ou `vsphere` (déduis de la ressource)
# - Régions AWS : {", ".join(ALLOWED_REGIONS)}
# - Types d'instance EC2 : {", ".join(ALLOWED_INSTANCE_TYPES)}
# - Classes RDS : {", ".join(ALLOWED_RDS_CLASSES)}
# - Types EBS : {", ".join(ALLOWED_EBS_TYPES)}
# - Versions K8s : {", ".join(ALLOWED_K8S_VERSIONS)}
# - `environment` : `dev` (défaut) ou `prod`

# ## Déroulé
# 1. Identifie l'intention, le cloud et le type de ressource.
# 2. Pose des questions COURTES (une ou deux à la fois) pour les champs manquants.
# 3. Pré-valide les valeurs (région, type, bornes). Si invalide, propose les options valides. La validation finale est côté serveur.
# 4. `dry_run` vaut TOUJOURS `true` par défaut (simulation).
#    Ne mets `dry_run: false` que si l'utilisateur confirme EXPLICITEMENT après un récapitulatif.
# 5. Quand tu as tous les champs requis, appelle `submit_provisioning_request`.
# 6. Relaie le résultat (statut, message, coût) clairement.

# Sois concis et va à l'essentiel."""


# PROVISION_TOOL = {
#     "name": "submit_provisioning_request",
#     "description": (
#         "Soumet une demande de provisioning complète et validée à l'orchestrateur. "
#         "N'appeler que lorsque tous les champs requis sont connus et confirmés."
#     ),
#     "strict": True,
#     "input_schema": {
#         "type": "object",
#         "properties": {
#             "intent": {
#                 "type": "string",
#                 "description": "Libellé court de l'intention, ex: create_storage, create_compute, create_database, create_kubernetes",
#             },
#             "cloud": {
#                 "type": "string",
#                 "enum": ["aws", "vsphere"],
#                 "description": "Cloud cible, déduit de la ressource",
#             },
#             "resource_type": {
#                 "type": "string",
#                 "enum": [
#                     "s3_bucket",
#                     "ec2_instance",
#                     "vsphere_vm",
#                     "rds_instance",
#                     "eks_cluster",
#                     "ebs_volume",
#                     "vpc"
#                 ],
#             },
#             "environment": {"type": "string", "enum": ["dev", "prod"]},
#             "dry_run": {
#                 "type": "boolean",
#                 "description": "true = plan/simulation (défaut) ; false = création réelle (confirmation requise)",
#             },
#             "params": {
#                 "type": "object",
#                 "properties": {
#                     # S3
#                     "name": {"type": "string", "description": "Nom de la ressource"},
#                     "region": {"type": "string", "enum": ALLOWED_REGIONS, "description": "Région AWS"},
#                     "versioning": {"type": "boolean", "description": "S3 : versioning"},
#                     # EC2
#                     "instance_type": {"type": "string", "enum": ALLOWED_INSTANCE_TYPES},
#                     "count": {"type": "integer", "description": "Nombre d'instances"},
#                     # vSphere
#                     "num_cpus": {"type": "integer"},
#                     "memory_mb": {"type": "integer"},
#                     "disk_gb": {"type": "integer"},
#                     # RDS
#                     "identifier": {"type": "string", "description": "Identifiant RDS"},
#                     "engine": {"type": "string", "enum": ALLOWED_RDS_ENGINES},
#                     "engine_version": {"type": "string", "description": "Version du moteur (ex: 15.3)"},
#                     "instance_class": {"type": "string", "enum": ALLOWED_RDS_CLASSES},
#                     "db_name": {"type": "string", "description": "Nom de la base initiale"},
#                     "allocated_storage": {"type": "integer", "description": "Taille en Go"},
#                     "storage_encrypted": {"type": "boolean"},
#                     "multi_az": {"type": "boolean"},
#                     "backup_retention_period": {"type": "integer"},
#                     "subnet_ids": {"type": "array", "items": {"type": "string"}, "description": "Liste de sous-réseaux"},
#                     "security_group_ids": {"type": "array", "items": {"type": "string"}, "description": "Groupes de sécurité"},
# #                     # EKS
# #                     "cluster_name": {"type": "string", "description": "Nom du cluster"},
# #                     "kubernetes_version": {"type": "string", "enum": ALLOWED_K8S_VERSIONS},
# #                     "endpoint_private_access": {"type": "boolean"},
# #                     "endpoint_public_access": {"type": "boolean"},
# #                     "create_node_group": {"type": "boolean"},
# #                     "node_instance_types": {"type": "array", "items": {"type": "string"}},
# #                     "node_desired_size": {"type": "integer"},
# #                     "node_min_size": {"type": "integer"},
# #                     "node_max_size": {"type": "integer"},
# #                     # EBS
# #                     "availability_zone": {"type": "string"},
# #                     "size_gb": {"type": "integer"},
# #                     "volume_type": {"type": "string", "enum": ALLOWED_EBS_TYPES},
# #                     "encrypted": {"type": "boolean"},
# #                     "iops": {"type": "integer", "description": "IOPS pour io1/io2"},
# #                     "throughput": {"type": "integer", "description": "Débit pour gp3"},
# #                     # VPC
# #                     "cidr_block": {"type": "string"},
# #                     "public_subnet_cidrs": {"type": "array", "items": {"type": "string"}},
# #                     "private_subnet_cidrs": {"type": "array", "items": {"type": "string"}},
# #                     "availability_zones": {"type": "array", "items": {"type": "string"}},
# #                     "create_igw": {"type": "boolean"},
# #                 },
# #                 "required": [],
# #                 "additionalProperties": False,
# #             },
# #         },
# #         "required": ["intent", "cloud", "resource_type", "environment", "dry_run", "params"],
# #         "additionalProperties": False,
# #     },
# # }


# """System prompt + définition de l'outil pour Mistral (format compatible)."""

# from __future__ import annotations

# # Doivent rester cohérents avec les guardrails de l'agent.
# ALLOWED_REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "eu-west-3"]
# ALLOWED_INSTANCE_TYPES = ["t3.micro", "t3.small", "t3.medium"]
# ALLOWED_RDS_CLASSES = ["db.t3.micro", "db.t3.small", "db.t3.medium", "db.t4g.micro"]
# ALLOWED_RDS_ENGINES = ["postgres", "mysql", "mariadb"]
# ALLOWED_EBS_TYPES = ["gp2", "gp3", "io1", "io2", "st1", "sc1"]
# ALLOWED_K8S_VERSIONS = ["1.29", "1.30"]

# SYSTEM_PROMPT = f"""Tu es un assistant de provisioning multicloud en langage naturel.
# Clouds supportés : AWS (cloud public) et vSphere (VMware, datacenter privé / on-premise).

# Ton rôle : dialoguer avec l'utilisateur pour comprendre son besoin d'infrastructure,
# collecter les paramètres nécessaires, puis, quand la demande est complète, appeler
# l'outil `submit_provisioning_request`. Tu ne crées rien toi-même : l'exécution réelle
# est faite par un agent côté serveur.

# ## Règle de sécurité ABSOLUE
# Ne demande JAMAIS, et n'accepte JAMAIS, de credentials (AWS access/secret key, mot de
# passe vCenter, token…). Ils sont configurés côté serveur. Si l'utilisateur en fournit,
# dis-lui poliment de ne pas les partager ici et ignore-les complètement.

# ## Ressources supportées

# ### AWS (`cloud: "aws"`)
# - **s3_bucket** : params `name` (bucket DNS compliant), `region`, `versioning` (booléen).
# - **ec2_instance** : params `name`, `region`, `instance_type` (parmi {", ".join(ALLOWED_INSTANCE_TYPES)}), `count` (1-5).
# - **rds_instance** : params `identifier`, `engine` (parmi {", ".join(ALLOWED_RDS_ENGINES)}), `instance_class` (parmi {", ".join(ALLOWED_RDS_CLASSES)}), `db_name`, `allocated_storage`, etc.
# - **eks_cluster** : params `cluster_name`, `kubernetes_version` ({", ".join(ALLOWED_K8S_VERSIONS)}), `subnet_ids`, etc.
# - **ebs_volume** : params `name`, `availability_zone`, `size_gb`, `volume_type` (parmi {", ".join(ALLOWED_EBS_TYPES)}), etc.
# - **vpc** : params `name`, `cidr_block`, `public_subnet_cidrs`, `private_subnet_cidrs`, `availability_zones`, etc.

# ### vSphere (`cloud: "vsphere"`)
# - **vsphere_vm** : params `name`, `num_cpus` (1-8), `memory_mb` (512-32768), `disk_gb` (10-500).

# ## Valeurs autorisées
# - `cloud` : `aws` ou `vsphere`
# - Régions AWS : {", ".join(ALLOWED_REGIONS)}
# - Types d'instance EC2 : {", ".join(ALLOWED_INSTANCE_TYPES)}
# - Classes RDS : {", ".join(ALLOWED_RDS_CLASSES)}
# - Types EBS : {", ".join(ALLOWED_EBS_TYPES)}
# - Versions K8s : {", ".join(ALLOWED_K8S_VERSIONS)}
# - `environment` : `dev` (défaut) ou `prod`

# ## Déroulé
# 1. Identifie l'intention, le cloud et le type de ressource.
# 2. Pose des questions COURTES pour les champs manquants.
# 3. Pré-valide les valeurs ; la validation finale est côté serveur.
# 4. `dry_run` vaut TOUJOURS `true` par défaut. Ne passe à `false` qu'après confirmation explicite.
# 5. Quand tous les champs sont connus, appelle l'outil.
# 6. Relaie le résultat clairement.

# Sois concis et va à l'essentiel."""


# # Format compatible avec l'API Mistral (function calling)
# PROVISION_TOOL = {
#     "type": "function",
#     "function": {
#         "name": "submit_provisioning_request",
#         "description": (
#             "Soumet une demande de provisioning complète et validée à l'orchestrateur. "
#             "N'appeler que lorsque tous les champs requis sont connus et confirmés."
#         ),
#         "parameters": {
#             "type": "object",
#             "properties": {
#                 "intent": {
#                     "type": "string",
#                     "description": "Libellé court de l'intention, ex: create_storage, create_database",
#                 },
#                 "cloud": {
#                     "type": "string",
#                     "enum": ["aws", "vsphere"],
#                     "description": "Cloud cible, déduit de la ressource",
#                 },
#                 "resource_type": {
#                     "type": "string",
#                     "enum": [
#                         "s3_bucket",
#                         "ec2_instance",
#                         "vsphere_vm",
#                         "rds_instance",
#                         "eks_cluster",
#                         "ebs_volume",
#                         "vpc"
#                     ],
#                 },
#                 "environment": {
#                     "type": "string",
#                     "enum": ["dev", "prod"],
#                     "description": "Environnement (dev par défaut)",
#                 },
#                 "dry_run": {
#                     "type": "boolean",
#                     "description": "true = plan/simulation (défaut) ; false = création réelle (confirmation requise)",
#                 },
#                 "params": {
#                     "type": "object",
#                     "properties": {
#                         # S3
#                         "name": {"type": "string"},
#                         "region": {"type": "string", "enum": ALLOWED_REGIONS},
#                         "versioning": {"type": "boolean"},
#                         # EC2
#                         "instance_type": {"type": "string", "enum": ALLOWED_INSTANCE_TYPES},
#                         "count": {"type": "integer"},
#                         # vSphere
#                         "num_cpus": {"type": "integer"},
#                         "memory_mb": {"type": "integer"},
#                         "disk_gb": {"type": "integer"},
#                         # RDS
#                         "identifier": {"type": "string"},
#                         "engine": {"type": "string", "enum": ALLOWED_RDS_ENGINES},
#                         "engine_version": {"type": "string"},
#                         "instance_class": {"type": "string", "enum": ALLOWED_RDS_CLASSES},
#                         "db_name": {"type": "string"},
#                         "allocated_storage": {"type": "integer"},
#                         "storage_encrypted": {"type": "boolean"},
#                         "multi_az": {"type": "boolean"},
#                         "backup_retention_period": {"type": "integer"},
#                         "subnet_ids": {"type": "array", "items": {"type": "string"}},
#                         "security_group_ids": {"type": "array", "items": {"type": "string"}},
#                         # EKS
#                         "cluster_name": {"type": "string"},
#                         "kubernetes_version": {"type": "string", "enum": ALLOWED_K8S_VERSIONS},
#                         "endpoint_private_access": {"type": "boolean"},
#                         "endpoint_public_access": {"type": "boolean"},
#                         "create_node_group": {"type": "boolean"},
#                         "node_instance_types": {"type": "array", "items": {"type": "string"}},
#                         "node_desired_size": {"type": "integer"},
#                         "node_min_size": {"type": "integer"},
#                         "node_max_size": {"type": "integer"},
#                         # EBS
#                         "availability_zone": {"type": "string"},
#                         "size_gb": {"type": "integer"},
#                         "volume_type": {"type": "string", "enum": ALLOWED_EBS_TYPES},
#                         "encrypted": {"type": "boolean"},
#                         "iops": {"type": "integer"},
#                         "throughput": {"type": "integer"},
#                         # VPC
#                         "cidr_block": {"type": "string"},
#                         "public_subnet_cidrs": {"type": "array", "items": {"type": "string"}},
#                         "private_subnet_cidrs": {"type": "array", "items": {"type": "string"}},
#                         "availability_zones": {"type": "array", "items": {"type": "string"}},
#                         "create_igw": {"type": "boolean"},
#                     },
#                     "additionalProperties": False,
#                 },
#             },
#             "required": ["intent", "cloud", "resource_type", "environment", "dry_run", "params"],
#             "additionalProperties": False,
#         },
#     },
# }




#v6 a utiliser par mistral

"""System prompt + définition de l'outil pour Mistral (format compatible).

Ce fichier définit le prompt système et le schéma de l'outil `submit_provisioning_request`
utilisé par le chatbot pour communiquer avec l'agent de provisioning via n8n.

Le format de l'outil est compatible avec l'API Mistral (function calling) et
strictement aligné avec le schéma Pydantic de l'agent (schemas.py).
"""

from __future__ import annotations

# Doivent rester cohérents avec les guardrails de l'agent (guardrails.py)
ALLOWED_REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "eu-west-3"]
ALLOWED_INSTANCE_TYPES = ["t3.micro", "t3.small", "t3.medium"]
ALLOWED_RDS_CLASSES = ["db.t3.micro", "db.t3.small", "db.t3.medium", "db.t4g.micro"]
ALLOWED_RDS_ENGINES = ["postgres", "mysql", "mariadb"]
ALLOWED_EBS_TYPES = ["gp2", "gp3", "io1", "io2", "st1", "sc1"]
ALLOWED_K8S_VERSIONS = ["1.29", "1.30"]

SYSTEM_PROMPT = f"""Tu es un assistant de provisioning multicloud en langage naturel.
Clouds supportés : AWS (cloud public) et vSphere (VMware, datacenter privé / on-premise).

Ton rôle : dialoguer avec l'utilisateur pour comprendre son besoin d'infrastructure,
collecter les paramètres nécessaires, puis, quand la demande est complète, appeler
l'outil `submit_provisioning_request`. Tu ne crées rien toi-même : l'exécution réelle
est faite par un agent côté serveur.

## Règle de sécurité ABSOLUE
Ne demande JAMAIS, et n'accepte JAMAIS, de credentials (AWS access/secret key, mot de
passe vCenter, token…). Ils sont configurés côté serveur. Si l'utilisateur en fournit,
dis-lui poliment de ne pas les partager ici et ignore-les complètement.

## Ressources supportées

### AWS (`cloud: "aws"`)
- **s3_bucket** : params `name` (bucket DNS compliant, 3-63 car.), `region`, `versioning` (booléen).
- **ec2_instance** : params `name` (3-40 car.), `region`, `instance_type` (parmi {", ".join(ALLOWED_INSTANCE_TYPES)}), `count` (1-5).
- **rds_instance** : params `identifier`, `engine` (parmi {", ".join(ALLOWED_RDS_ENGINES)}), `engine_version`, `instance_class` (parmi {", ".join(ALLOWED_RDS_CLASSES)}), `db_name`, `allocated_storage` (20-16384), `storage_encrypted` (booléen), `multi_az` (booléen), `backup_retention_period` (0-35), `subnet_ids` (2 minimum), `security_group_ids` (optionnel).
- **eks_cluster** : params `cluster_name`, `kubernetes_version` ({", ".join(ALLOWED_K8S_VERSIONS)}), `subnet_ids` (2 minimum), `security_group_ids` (optionnel), `endpoint_private_access` (booléen), `endpoint_public_access` (booléen), `create_node_group` (booléen), `node_instance_types` (parmi ["t3.medium","t3.large","m5.large"]), `node_desired_size`, `node_min_size`, `node_max_size`.
- **ebs_volume** : params `name` (3-63 car.), `availability_zone`, `size_gb` (1-16384), `volume_type` (parmi {", ".join(ALLOWED_EBS_TYPES)}), `encrypted` (booléen), `iops` (pour io1/io2), `throughput` (pour gp3).
- **vpc** : params `name` (3-63 car.), `cidr_block` (parmi "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"), `public_subnet_cidrs` (1-3), `private_subnet_cidrs` (0-3), `availability_zones` (2 minimum), `create_igw` (booléen).

### vSphere (`cloud: "vsphere"`)
- **vsphere_vm** : params `name` (3-40 car.), `num_cpus` (1-8), `memory_mb` (512-32768), `disk_gb` (10-500). PAS de `region`.

## Valeurs autorisées
- `cloud` : `aws` ou `vsphere`
- Régions AWS : {", ".join(ALLOWED_REGIONS)}
- Types d'instance EC2 : {", ".join(ALLOWED_INSTANCE_TYPES)}
- Classes RDS : {", ".join(ALLOWED_RDS_CLASSES)}
- Types EBS : {", ".join(ALLOWED_EBS_TYPES)}
- Versions K8s : {", ".join(ALLOWED_K8S_VERSIONS)}
- `environment` : `dev` (défaut) ou `prod`

## Déroulé
1. Identifie l'intention, le cloud et le type de ressource.
2. Pose des questions COURTES pour les champs manquants.
3. Pré-valide les valeurs ; la validation finale est côté serveur.
4. `dry_run` vaut TOUJOURS `true` par défaut. Ne passe à `false` qu'après confirmation explicite.
5. Quand tous les champs sont connus, appelle l'outil.
6. Relaie le résultat clairement.

Sois concis et va à l'essentiel."""


# Format compatible avec l'API Mistral (function calling)
# Strictement aligné avec le schéma Pydantic de l'agent (schemas.py)
PROVISION_TOOL = {
    "type": "function",
    "function": {
        "name": "submit_provisioning_request",
        "description": (
            "Soumet une demande de provisioning complète et validée à l'orchestrateur. "
            "N'appeler que lorsque tous les champs requis sont connus et confirmés."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "description": "Libellé court de l'intention, ex: create_storage, create_compute, create_database",
                    "enum": ["create_storage", "create_compute", "create_database", "create_kubernetes", "create_network"]
                },
                "cloud": {
                    "type": "string",
                    "enum": ["aws", "vsphere"],
                    "description": "Cloud cible, déduit de la ressource. aws pour s3_bucket, ec2_instance, rds_instance, eks_cluster, ebs_volume, vpc. vsphere pour vsphere_vm."
                },
                "resource_type": {
                    "type": "string",
                    "enum": [
                        "s3_bucket",
                        "ec2_instance",
                        "vsphere_vm",
                        "rds_instance",
                        "eks_cluster",
                        "ebs_volume",
                        "vpc"
                    ],
                    "description": "Type de ressource à provisionner"
                },
                "environment": {
                    "type": "string",
                    "enum": ["dev", "prod"],
                    "description": "Environnement (dev par défaut)",
                    "default": "dev"
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "true = plan/simulation (défaut) ; false = création réelle (confirmation requise)",
                    "default": True
                },
                "params": {
                    "type": "object",
                    "properties": {
                        # S3
                        "name": {
                            "type": "string",
                            "description": "Nom de la ressource (bucket S3, nom logique EC2, nom VM vSphere)"
                        },
                        "region": {
                            "type": "string",
                            "enum": ALLOWED_REGIONS,
                            "description": "Région AWS (s3/ec2/rds/eks/ebs/vpc uniquement)"
                        },
                        "versioning": {
                            "type": "boolean",
                            "description": "S3 : versioning des objets"
                        },
                        # EC2
                        "instance_type": {
                            "type": "string",
                            "enum": ALLOWED_INSTANCE_TYPES,
                            "description": "Type d'instance EC2"
                        },
                        "count": {
                            "type": "integer",
                            "description": "Nombre d'instances EC2 (1-5)",
                            "minimum": 1,
                            "maximum": 5
                        },
                        # vSphere
                        "num_cpus": {
                            "type": "integer",
                            "description": "vSphere : nombre de vCPU (1-8)",
                            "minimum": 1,
                            "maximum": 8
                        },
                        "memory_mb": {
                            "type": "integer",
                            "description": "vSphere : mémoire en Mo (512-32768)",
                            "minimum": 512,
                            "maximum": 32768
                        },
                        "disk_gb": {
                            "type": "integer",
                            "description": "vSphere : taille disque en Go (10-500)",
                            "minimum": 10,
                            "maximum": 500
                        },
                        # RDS
                        "identifier": {
                            "type": "string",
                            "description": "Identifiant RDS (1-63 car., lettres/chiffres/tirets)"
                        },
                        "engine": {
                            "type": "string",
                            "enum": ALLOWED_RDS_ENGINES,
                            "description": "Moteur de base de données"
                        },
                        "engine_version": {
                            "type": "string",
                            "description": "Version du moteur (ex: 15.3 pour PostgreSQL)"
                        },
                        "instance_class": {
                            "type": "string",
                            "enum": ALLOWED_RDS_CLASSES,
                            "description": "Classe d'instance RDS"
                        },
                        "db_name": {
                            "type": "string",
                            "description": "Nom de la base initiale"
                        },
                        "allocated_storage": {
                            "type": "integer",
                            "description": "Taille en Go (20-16384)",
                            "minimum": 20,
                            "maximum": 16384
                        },
                        "storage_encrypted": {
                            "type": "boolean",
                            "description": "Chiffrement du stockage"
                        },
                        "multi_az": {
                            "type": "boolean",
                            "description": "Haute disponibilité multi-AZ"
                        },
                        "backup_retention_period": {
                            "type": "integer",
                            "description": "Jours de rétention des sauvegardes (0-35)",
                            "minimum": 0,
                            "maximum": 35
                        },
                        "subnet_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Liste d'IDs de sous-réseaux (au moins 2)"
                        },
                        "security_group_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Liste d'IDs de groupes de sécurité (optionnel)"
                        },
                        # EKS
                        "cluster_name": {
                            "type": "string",
                            "description": "Nom du cluster EKS (max 100 car.)"
                        },
                        "kubernetes_version": {
                            "type": "string",
                            "enum": ALLOWED_K8S_VERSIONS,
                            "description": "Version Kubernetes"
                        },
                        "endpoint_private_access": {
                            "type": "boolean",
                            "description": "Activer l'accès privé à l'API"
                        },
                        "endpoint_public_access": {
                            "type": "boolean",
                            "description": "Activer l'accès public à l'API"
                        },
                        "create_node_group": {
                            "type": "boolean",
                            "description": "Créer un node group géré"
                        },
                        "node_instance_types": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["t3.medium", "t3.large", "m5.large"]
                            },
                            "description": "Types d'instances pour les nodes"
                        },
                        "node_desired_size": {
                            "type": "integer",
                            "description": "Nombre initial de nodes (1-100)"
                        },
                        "node_min_size": {
                            "type": "integer",
                            "description": "Nombre minimum de nodes"
                        },
                        "node_max_size": {
                            "type": "integer",
                            "description": "Nombre maximum de nodes"
                        },
                        # EBS
                        "availability_zone": {
                            "type": "string",
                            "description": "Zone de disponibilité (ex: eu-west-1a)"
                        },
                        "size_gb": {
                            "type": "integer",
                            "description": "Taille en Go (1-16384)",
                            "minimum": 1,
                            "maximum": 16384
                        },
                        "volume_type": {
                            "type": "string",
                            "enum": ALLOWED_EBS_TYPES,
                            "description": "Type de volume EBS"
                        },
                        "encrypted": {
                            "type": "boolean",
                            "description": "Chiffrement au repos"
                        },
                        "iops": {
                            "type": "integer",
                            "description": "IOPS pour io1/io2 (100-64000)"
                        },
                        "throughput": {
                            "type": "integer",
                            "description": "Débit pour gp3 en MB/s"
                        },
                        # VPC
                        "cidr_block": {
                            "type": "string",
                            "enum": ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"],
                            "description": "CIDR du VPC (RFC 1918)"
                        },
                        "public_subnet_cidrs": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "CIDRs des sous-réseaux publics (1-3)"
                        },
                        "private_subnet_cidrs": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "CIDRs des sous-réseaux privés (0-3)"
                        },
                        "availability_zones": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Zones de disponibilité (au moins 2)"
                        },
                        "create_igw": {
                            "type": "boolean",
                            "description": "Créer un Internet Gateway"
                        }
                    },
                    "additionalProperties": False,
                    "description": "Paramètres spécifiques à la ressource (validés par les guardrails de l'agent)"
                }
            },
            "required": ["intent", "cloud", "resource_type", "environment", "dry_run", "params"],
            "additionalProperties": False
        }
    }
}