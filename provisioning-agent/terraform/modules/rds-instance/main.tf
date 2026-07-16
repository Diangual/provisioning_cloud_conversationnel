# Module RDS paramétré — instance de base de données (PostgreSQL, MySQL, etc.)
# Appelé par l'agent avec des variables validées.
# Le provider AWS (region, credentials) est configuré dans le module racine généré par l'agent.

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

locals {
  tags = merge(var.tags, {
    Name        = var.identifier
    ManagedBy   = "provisioning-agent"
    Environment = var.environment
    Requester   = var.requester
  })
}

# Groupe de sous-réseaux (subnet group) pour RDS
resource "aws_db_subnet_group" "this" {
  name        = var.subnet_group_name != null ? var.subnet_group_name : "${var.identifier}-subnet-group"
  description = "Subnet group for RDS instance ${var.identifier}"
  subnet_ids  = var.subnet_ids

  tags = local.tags
}

# Optionnel : groupe de paramètres personnalisé
resource "aws_db_parameter_group" "this" {
  count = var.parameter_group_name == null ? 1 : 0

  name   = "${var.identifier}-params"
  family = var.parameter_group_family

  dynamic "parameter" {
    for_each = var.parameters
    content {
      name         = parameter.value.name
      value        = parameter.value.value
      apply_method = parameter.value.apply_method
    }
  }

  tags = local.tags
}

# Instance RDS principale
resource "aws_db_instance" "this" {
  identifier = var.identifier

  engine         = var.engine
  engine_version = var.engine_version
  instance_class = var.instance_class

  allocated_storage     = var.allocated_storage
  max_allocated_storage = var.max_allocated_storage
  storage_type          = var.storage_type
  storage_encrypted     = var.storage_encrypted
  kms_key_id            = var.kms_key_id

  db_name  = var.db_name
  username = var.username
  password = var.password

  db_subnet_group_name   = aws_db_subnet_group.this.name
  parameter_group_name   = var.parameter_group_name != null ? var.parameter_group_name : aws_db_parameter_group.this[0].name
  vpc_security_group_ids = var.vpc_security_group_ids

  backup_retention_period = var.backup_retention_period
  backup_window           = var.backup_window
  maintenance_window      = var.maintenance_window

  multi_az               = var.multi_az
  publicly_accessible    = var.publicly_accessible
  skip_final_snapshot    = var.skip_final_snapshot
  final_snapshot_identifier = var.final_snapshot_identifier

  enabled_cloudwatch_logs_exports = var.cloudwatch_logs_exports

  deletion_protection = var.deletion_protection

  tags = local.tags
}