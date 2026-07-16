"""Tests unitaires pour les garde-fous (guardrails.py).

Chaque test vérifie que les validations déterministes rejettent les requêtes
non conformes et acceptent les requêtes valides.
"""

import pytest

from app.guardrails import GuardrailViolation, cost_within_budget, validate
from app.schemas import Cloud, Environment, ProvisionRequest, ResourceType


# Helpers

def _req(resource_type: ResourceType, cloud: Cloud = Cloud.aws, **params) -> ProvisionRequest:
    """Helper générique pour construire une requête de test."""
    return ProvisionRequest(
        intent="test_intent",
        cloud=cloud,
        resource_type=resource_type,
        user_id="touba.cisse@orange-sonatel.com",
        params=params,
    )


def _s3_req(**params) -> ProvisionRequest:
    return _req(ResourceType.s3_bucket, Cloud.aws, **params)


def _ec2_req(**params) -> ProvisionRequest:
    return _req(ResourceType.ec2_instance, Cloud.aws, **params)


def _vsphere_req(**params) -> ProvisionRequest:
    return _req(ResourceType.vsphere_vm, Cloud.vsphere, **params)


def _rds_req(**params) -> ProvisionRequest:
    return _req(ResourceType.rds_instance, Cloud.aws, **params)


def _eks_req(**params) -> ProvisionRequest:
    return _req(ResourceType.eks_cluster, Cloud.aws, **params)


def _ebs_req(**params) -> ProvisionRequest:
    return _req(ResourceType.ebs_volume, Cloud.aws, **params)


def _vpc_req(**params) -> ProvisionRequest:
    return _req(ResourceType.vpc, Cloud.aws, **params)



# S3 Bucket

def test_valid_s3_request_passes():
    validate(_s3_req(name="prod-logs-bucket-2026", region="us-east-1", versioning=True))


def test_rejects_s3_unknown_region():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_s3_req(name="ok-bucket", region="moon-base-1"))
    assert any("région" in r for r in exc.value.reasons)


def test_rejects_s3_invalid_bucket_name():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_s3_req(name="Invalid_Bucket_NAME"))
    assert any("nom de bucket" in r for r in exc.value.reasons)


# EC2 Instance

def test_valid_ec2_request_passes():
    validate(_ec2_req(name="web-srv", region="eu-west-1", instance_type="t3.micro", count=2))


def test_rejects_ec2_bad_instance_type():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ec2_req(name="web-srv", region="eu-west-1", instance_type="m5.24xlarge", count=1))
    assert any("instance_type" in r for r in exc.value.reasons)


def test_rejects_ec2_count_out_of_bounds():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ec2_req(name="web-srv", region="eu-west-1", instance_type="t3.micro", count=99))
    assert any("count" in r for r in exc.value.reasons)


def test_rejects_ec2_invalid_name():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ec2_req(name="Bad_Name", region="eu-west-1", instance_type="t3.micro", count=1))
    assert any("nom EC2" in r for r in exc.value.reasons)


# vSphere VM

def test_valid_vsphere_request_passes():
    validate(_vsphere_req(name="app-vm", num_cpus=2, memory_mb=4096, disk_gb=40))


def test_rejects_vsphere_cloud_resource_mismatch():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vsphere_req(cloud=Cloud.aws, name="app-vm", num_cpus=2, memory_mb=4096, disk_gb=40))
    assert any("vsphere" in r for r in exc.value.reasons)


def test_rejects_vsphere_specs_out_of_bounds():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vsphere_req(name="app-vm", num_cpus=99, memory_mb=4096, disk_gb=40))
    assert any("num_cpus" in r for r in exc.value.reasons)


# RDS Instance

def test_valid_rds_request_passes():
    validate(_rds_req(
        identifier="mydb",
        engine="postgres",
        engine_version="15.3",
        instance_class="db.t3.micro",
        db_name="myapp",
        allocated_storage=20,
        multi_az=False,
        backup_retention_period=7,
        subnet_ids=["subnet-123", "subnet-456"],
        security_group_ids=["sg-789"]
    ))


def test_rejects_rds_invalid_identifier():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_rds_req(
            identifier="Bad_Identifier!",
            engine="postgres",
            instance_class="db.t3.micro",
            db_name="myapp",
            subnet_ids=["subnet-123", "subnet-456"]
        ))
    assert any("identifiant" in r for r in exc.value.reasons)


def test_rejects_rds_invalid_engine():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_rds_req(
            identifier="mydb",
            engine="mongodb",
            instance_class="db.t3.micro",
            db_name="myapp",
            subnet_ids=["subnet-123", "subnet-456"]
        ))
    assert any("engine" in r for r in exc.value.reasons)


def test_rejects_rds_invalid_instance_class():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_rds_req(
            identifier="mydb",
            engine="postgres",
            instance_class="db.r5.large",
            db_name="myapp",
            subnet_ids=["subnet-123", "subnet-456"]
        ))
    assert any("instance_class" in r for r in exc.value.reasons)


def test_rejects_rds_allocated_storage_too_small():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_rds_req(
            identifier="mydb",
            engine="postgres",
            instance_class="db.t3.micro",
            db_name="myapp",
            allocated_storage=5,
            subnet_ids=["subnet-123", "subnet-456"]
        ))
    assert any("allocated_storage" in r for r in exc.value.reasons)


def test_rejects_rds_missing_subnet_ids():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_rds_req(
            identifier="mydb",
            engine="postgres",
            instance_class="db.t3.micro",
            db_name="myapp"
        ))
    assert any("subnet_ids" in r for r in exc.value.reasons)


# EKS Cluster

def test_valid_eks_request_passes():
    validate(_eks_req(
        cluster_name="my-cluster",
        kubernetes_version="1.29",
        subnet_ids=["subnet-1", "subnet-2"],
        create_node_group=True,
        node_instance_types=["t3.medium"],
        node_desired_size=2,
        node_min_size=1,
        node_max_size=3
    ))


def test_rejects_eks_invalid_cluster_name():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_eks_req(
            cluster_name="Bad_Cluster!",
            subnet_ids=["subnet-1", "subnet-2"]
        ))
    assert any("cluster EKS" in r for r in exc.value.reasons)


def test_rejects_eks_invalid_k8s_version():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_eks_req(
            cluster_name="my-cluster",
            kubernetes_version="1.28",
            subnet_ids=["subnet-1", "subnet-2"]
        ))
    assert any("kubernetes_version" in r for r in exc.value.reasons)


def test_rejects_eks_missing_subnet_ids():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_eks_req(cluster_name="my-cluster"))
    assert any("subnet_ids" in r for r in exc.value.reasons)


def test_rejects_eks_node_type_not_allowed():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_eks_req(
            cluster_name="my-cluster",
            subnet_ids=["subnet-1", "subnet-2"],
            create_node_group=True,
            node_instance_types=["m5.24xlarge"]
        ))
    assert any("instance" in r for r in exc.value.reasons)


def test_rejects_eks_node_count_out_of_bounds():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_eks_req(
            cluster_name="my-cluster",
            subnet_ids=["subnet-1", "subnet-2"],
            create_node_group=True,
            node_desired_size=150,
            node_min_size=1,
            node_max_size=200
        ))
    assert any("node_desired_size" in r for r in exc.value.reasons)


# EBS Volume

def test_valid_ebs_request_passes():
    validate(_ebs_req(
        name="data-vol",
        availability_zone="eu-west-1a",
        size_gb=50,
        volume_type="gp3",
        encrypted=True
    ))


def test_rejects_ebs_invalid_name():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ebs_req(
            name="Bad_Vol",
            availability_zone="eu-west-1a",
            size_gb=10
        ))
    assert any("nom de volume" in r for r in exc.value.reasons)


def test_rejects_ebs_invalid_availability_zone():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ebs_req(
            name="data-vol",
            availability_zone="invalid-zone",
            size_gb=10
        ))
    assert any("availability_zone" in r for r in exc.value.reasons)


def test_rejects_ebs_size_out_of_bounds():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ebs_req(
            name="data-vol",
            availability_zone="eu-west-1a",
            size_gb=20000
        ))
    assert any("size_gb" in r for r in exc.value.reasons)


def test_rejects_ebs_invalid_volume_type():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ebs_req(
            name="data-vol",
            availability_zone="eu-west-1a",
            size_gb=10,
            volume_type="invalid-type"
        ))
    assert any("volume_type" in r for r in exc.value.reasons)


def test_rejects_ebs_missing_iops_for_io1():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_ebs_req(
            name="data-vol",
            availability_zone="eu-west-1a",
            size_gb=10,
            volume_type="io1"
        ))
    assert any("iops" in r for r in exc.value.reasons)


# VPC

def test_valid_vpc_request_passes():
    validate(_vpc_req(
        name="my-vpc",
        cidr_block="10.0.0.0/16",
        public_subnet_cidrs=["10.0.1.0/24", "10.0.2.0/24"],
        private_subnet_cidrs=["10.0.3.0/24"],
        availability_zones=["eu-west-1a", "eu-west-1b"],
        create_igw=True
    ))


def test_rejects_vpc_invalid_cidr():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vpc_req(
            name="my-vpc",
            cidr_block="192.168.0.0/16",
            public_subnet_cidrs=["192.168.1.0/24"],
            availability_zones=["eu-west-1a"]
        ))
    assert any("cidr_block" in r for r in exc.value.reasons)


def test_rejects_vpc_subnet_not_in_cidr():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vpc_req(
            name="my-vpc",
            cidr_block="10.0.0.0/16",
            public_subnet_cidrs=["10.1.1.0/24"],
            availability_zones=["eu-west-1a", "eu-west-1b"]
        ))
    assert any("sous-réseau" in r for r in exc.value.reasons)


def test_rejects_vpc_too_few_public_subnets():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vpc_req(
            name="my-vpc",
            cidr_block="10.0.0.0/16",
            public_subnet_cidrs=[],
            availability_zones=["eu-west-1a", "eu-west-1b"]
        ))
    assert any("public_subnet_cidrs" in r for r in exc.value.reasons)


def test_rejects_vpc_too_many_private_subnets():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vpc_req(
            name="my-vpc",
            cidr_block="10.0.0.0/16",
            public_subnet_cidrs=["10.0.1.0/24"],
            private_subnet_cidrs=["10.0.2.0/24", "10.0.3.0/24", "10.0.4.0/24", "10.0.5.0/24"],
            availability_zones=["eu-west-1a", "eu-west-1b"]
        ))
    assert any("private_subnet_cidrs" in r for r in exc.value.reasons)


def test_rejects_vpc_too_few_availability_zones():
    with pytest.raises(GuardrailViolation) as exc:
        validate(_vpc_req(
            name="my-vpc",
            cidr_block="10.0.0.0/16",
            public_subnet_cidrs=["10.0.1.0/24"],
            availability_zones=["eu-west-1a"]
        ))
    assert any("availability_zones" in r for r in exc.value.reasons)


# Budget tests

def test_budget_cap():
    assert cost_within_budget(0.02, Environment.dev)
    assert not cost_within_budget(999.0, Environment.dev)
    assert cost_within_budget(300.0, Environment.prod)