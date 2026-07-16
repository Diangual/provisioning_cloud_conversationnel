# """Vérifie le HCL généré par le runner (sans exécuter Terraform)."""

# from pathlib import Path

# from app.terraform_runner import _provider_block, _root_module


# def test_root_module_contains_provider_and_module():
#     hcl = _root_module("s3-bucket", {"name": "b", "region": "eu-west-1"}, "aws", "eu-west-1")
#     # provider configuré dans le root (best practice), pointant la bonne région
#     assert 'provider "aws"' in hcl
#     assert 'region = "eu-west-1"' in hcl
#     assert 'source  = "hashicorp/aws"' in hcl
#     # le module est instancié avec ses variables (key = json(value))
#     assert 'module "resource"' in hcl
#     assert 'name = "b"' in hcl
#     assert "output" in hcl


# def test_provider_block_profile_optional():
#     # par défaut (pas de profil) -> pas de ligne profile
#     assert "profile" not in _provider_block("aws", "us-east-1")


# def test_child_module_has_no_provider_block():
#     """Le module enfant déclare required_providers mais NE configure PAS le provider."""
#     main_tf = (
#         Path(__file__).resolve().parent.parent
#         / "terraform" / "modules" / "s3-bucket" / "main.tf"
#     ).read_text(encoding="utf-8")
#     assert "required_providers" in main_tf
#     # pas de BLOC provider (le substring peut apparaître en commentaire)
#     assert 'provider "aws" {' not in main_tf


# def test_root_module_renders_ec2_vars():
#     hcl = _root_module(
#         "ec2-instance",
#         {"name": "web", "region": "eu-west-1", "instance_type": "t3.micro", "instance_count": 2},
#         "aws",
#         "eu-west-1",
#     )
#     assert 'source  = "hashicorp/aws"' in hcl
#     assert 'source = "' in hcl and "ec2-instance" in hcl
#     assert 'instance_type = "t3.micro"' in hcl
#     assert "instance_count = 2" in hcl


# def test_ec2_module_exists_and_has_no_provider_block():
#     main_tf = (
#         Path(__file__).resolve().parent.parent
#         / "terraform" / "modules" / "ec2-instance" / "main.tf"
#     ).read_text(encoding="utf-8")
#     assert "required_providers" in main_tf
#     assert 'provider "aws" {' not in main_tf
#     # `count` est un mot réservé : la variable doit s'appeler instance_count.
#     assert "var.instance_count" in main_tf


# def test_provider_block_vsphere():
#     hcl = _provider_block("vsphere", "")
#     assert 'provider "vsphere"' in hcl
#     assert 'source  = "hashicorp/vsphere"' in hcl
#     assert "allow_unverified_ssl" in hcl
#     # pas de provider aws quand on cible vsphere
#     assert 'provider "aws"' not in hcl


# def test_root_module_renders_vsphere_vars():
#     hcl = _root_module(
#         "vsphere-vm",
#         {"name": "app-vm", "num_cpus": 2, "memory_mb": 4096, "disk_gb": 40},
#         "vsphere",
#         "",
#     )
#     assert 'provider "vsphere"' in hcl
#     assert "vsphere-vm" in hcl
#     assert "num_cpus = 2" in hcl
#     assert "memory_mb = 4096" in hcl


# def test_vsphere_module_exists_and_has_no_provider_block():
#     main_tf = (
#         Path(__file__).resolve().parent.parent
#         / "terraform" / "modules" / "vsphere-vm" / "main.tf"
#     ).read_text(encoding="utf-8")
#     assert "required_providers" in main_tf
#     assert 'provider "vsphere" {' not in main_tf
#     # clone depuis un template
#     assert "clone" in main_tf and "template_uuid" in main_tf



"""Vérifie le HCL généré par le runner (sans exécuter Terraform)."""

from pathlib import Path

from app.terraform_runner import _provider_block, _root_module


def test_root_module_contains_provider_and_module():
    hcl = _root_module("s3-bucket", {"name": "b", "region": "eu-west-1"}, "aws", "eu-west-1")
    # provider configuré dans le root (best practice), pointant la bonne région
    assert 'provider "aws"' in hcl
    assert 'region = "eu-west-1"' in hcl
    assert 'source  = "hashicorp/aws"' in hcl
    # le module est instancié avec ses variables (key = json(value))
    assert 'module "resource"' in hcl
    assert 'name = "b"' in hcl
    assert "output" in hcl


def test_provider_block_profile_optional():
    # par défaut (pas de profil) -> pas de ligne profile
    assert "profile" not in _provider_block("aws", "us-east-1")


def test_child_module_has_no_provider_block():
    """Le module enfant déclare required_providers mais NE configure PAS le provider."""
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "s3-bucket" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    # pas de BLOC provider (le substring peut apparaître en commentaire)
    assert 'provider "aws" {' not in main_tf


def test_root_module_renders_ec2_vars():
    hcl = _root_module(
        "ec2-instance",
        {"name": "web", "region": "eu-west-1", "instance_type": "t3.micro", "instance_count": 2},
        "aws",
        "eu-west-1",
    )
    assert 'source  = "hashicorp/aws"' in hcl
    assert 'source = "' in hcl and "ec2-instance" in hcl
    assert 'instance_type = "t3.micro"' in hcl
    assert "instance_count = 2" in hcl


def test_ec2_module_exists_and_has_no_provider_block():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "ec2-instance" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    assert 'provider "aws" {' not in main_tf
    # `count` est un mot réservé : la variable doit s'appeler instance_count.
    assert "var.instance_count" in main_tf


def test_provider_block_vsphere():
    hcl = _provider_block("vsphere", "")
    assert 'provider "vsphere"' in hcl
    assert 'source  = "hashicorp/vsphere"' in hcl
    assert "allow_unverified_ssl" in hcl
    # pas de provider aws quand on cible vsphere
    assert 'provider "aws"' not in hcl


def test_root_module_renders_vsphere_vars():
    hcl = _root_module(
        "vsphere-vm",
        {"name": "app-vm", "num_cpus": 2, "memory_mb": 4096, "disk_gb": 40},
        "vsphere",
        "",
    )
    assert 'provider "vsphere"' in hcl
    assert "vsphere-vm" in hcl
    assert "num_cpus = 2" in hcl
    assert "memory_mb = 4096" in hcl


def test_vsphere_module_exists_and_has_no_provider_block():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "vsphere-vm" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    assert 'provider "vsphere" {' not in main_tf
    # clone depuis un template
    assert "clone" in main_tf and "template_uuid" in main_tf


# --- Tests pour RDS instance -----------------------------------------------

def test_root_module_renders_rds_vars():
    params = {
        "identifier": "my-db",
        "engine": "postgres",
        "engine_version": "15.3",
        "instance_class": "db.t3.micro",
        "db_name": "myapp",
        "username": "admin",
        "password": "secret",
        "allocated_storage": 20,
        "max_allocated_storage": 100,
        "storage_encrypted": True,
        "multi_az": False,
        "publicly_accessible": False,
        "deletion_protection": False,
        "backup_retention_period": 7,
        "subnet_ids": ["subnet-123", "subnet-456"],
        "security_group_ids": ["sg-789"],
    }
    hcl = _root_module("rds-instance", params, "aws", "eu-west-1")
    assert 'provider "aws"' in hcl
    assert 'region = "eu-west-1"' in hcl
    assert 'module "resource"' in hcl
    assert 'source = "' in hcl and "rds-instance" in hcl
    assert 'identifier = "my-db"' in hcl
    assert 'engine = "postgres"' in hcl
    assert 'instance_class = "db.t3.micro"' in hcl
    assert 'username = "admin"' in hcl
    assert 'password = "secret"' in hcl
    assert 'allocated_storage = 20' in hcl
    assert 'multi_az = false' in hcl
    assert 'subnet_ids = ["subnet-123", "subnet-456"]' in hcl


def test_rds_module_exists_and_has_no_provider_block():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "rds-instance" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    assert 'provider "aws" {' not in main_tf
    assert 'aws_db_instance' in main_tf or 'aws_db_subnet_group' in main_tf


def test_rds_module_uses_variables():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "rds-instance" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "var.identifier" in main_tf
    assert "var.engine" in main_tf
    assert "var.instance_class" in main_tf
    assert "var.username" in main_tf
    assert "var.password" in main_tf
    assert "var.subnet_ids" in main_tf or "aws_db_subnet_group" in main_tf


# --- Tests pour EKS cluster ------------------------------------------------

def test_root_module_renders_eks_vars():
    params = {
        "cluster_name": "my-cluster",
        "kubernetes_version": "1.30",
        "subnet_ids": ["subnet-1", "subnet-2"],
        "security_group_ids": ["sg-eks"],
        "endpoint_private_access": True,
        "endpoint_public_access": False,
        "create_node_group": True,
        "node_instance_types": ["t3.medium"],
        "node_desired_size": 2,
        "node_min_size": 1,
        "node_max_size": 3,
    }
    hcl = _root_module("eks-cluster", params, "aws", "eu-west-1")
    assert 'provider "aws"' in hcl
    assert 'region = "eu-west-1"' in hcl
    assert 'module "resource"' in hcl
    assert 'source = "' in hcl and "eks-cluster" in hcl
    assert 'cluster_name = "my-cluster"' in hcl
    assert 'kubernetes_version = "1.30"' in hcl
    assert 'subnet_ids = ["subnet-1", "subnet-2"]' in hcl
    assert 'node_desired_size = 2' in hcl


def test_eks_module_exists_and_has_no_provider_block():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "eks-cluster" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    assert 'provider "aws" {' not in main_tf
    assert 'resource "aws_eks_cluster"' in main_tf


def test_eks_module_uses_variables():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "eks-cluster" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "var.cluster_name" in main_tf
    assert "var.subnet_ids" in main_tf
    assert "var.kubernetes_version" in main_tf


# --- Tests pour EBS volume ------------------------------------------------

def test_root_module_renders_ebs_vars():
    params = {
        "name": "data-vol",
        "availability_zone": "eu-west-1a",
        "size_gb": 50,
        "volume_type": "gp3",
        "encrypted": True,
        "iops": 3000,
        "throughput": 125,
    }
    hcl = _root_module("ebs-volume", params, "aws", "eu-west-1")
    assert 'provider "aws"' in hcl
    assert 'module "resource"' in hcl
    assert 'source = "' in hcl and "ebs-volume" in hcl
    assert 'name = "data-vol"' in hcl
    assert 'availability_zone = "eu-west-1a"' in hcl
    assert 'size_gb = 50' in hcl
    assert 'volume_type = "gp3"' in hcl
    assert 'encrypted = true' in hcl


def test_ebs_module_exists_and_has_no_provider_block():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "ebs-volume" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    assert 'provider "aws" {' not in main_tf
    assert 'resource "aws_ebs_volume"' in main_tf


def test_ebs_module_uses_variables():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "ebs-volume" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "var.name" in main_tf
    assert "var.availability_zone" in main_tf
    assert "var.size_gb" in main_tf
    assert "var.volume_type" in main_tf


# --- Tests pour VPC --------------------------------------------------------

def test_root_module_renders_vpc_vars():
    params = {
        "name": "my-vpc",
        "cidr_block": "10.0.0.0/16",
        "public_subnet_cidrs": ["10.0.1.0/24", "10.0.2.0/24"],
        "private_subnet_cidrs": ["10.0.3.0/24", "10.0.4.0/24"],
        "availability_zones": ["eu-west-1a", "eu-west-1b"],
        "create_igw": True,
    }
    hcl = _root_module("vpc", params, "aws", "eu-west-1")
    assert 'provider "aws"' in hcl
    assert 'region = "eu-west-1"' in hcl
    assert 'module "resource"' in hcl
    assert 'source = "' in hcl and "vpc" in hcl
    assert 'cidr_block = "10.0.0.0/16"' in hcl
    assert 'public_subnet_cidrs = ["10.0.1.0/24", "10.0.2.0/24"]' in hcl
    assert 'private_subnet_cidrs = ["10.0.3.0/24", "10.0.4.0/24"]' in hcl
    assert 'availability_zones = ["eu-west-1a", "eu-west-1b"]' in hcl
    assert 'create_igw = true' in hcl


def test_vpc_module_exists_and_has_no_provider_block():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "vpc" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "required_providers" in main_tf
    assert 'provider "aws" {' not in main_tf
    assert 'resource "aws_vpc"' in main_tf
    assert 'resource "aws_subnet"' in main_tf


def test_vpc_module_uses_variables():
    main_tf = (
        Path(__file__).resolve().parent.parent
        / "terraform" / "modules" / "vpc" / "main.tf"
    ).read_text(encoding="utf-8")
    assert "var.cidr_block" in main_tf
    assert "var.public_subnet_cidrs" in main_tf
    assert "var.private_subnet_cidrs" in main_tf
    assert "var.availability_zones" in main_tf