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
    Name        = var.name
    ManagedBy   = "provisioning-agent"
    Environment = var.environment
    Requester   = var.requester
  })
}

resource "aws_ebs_volume" "this" {
  availability_zone = var.availability_zone
  size              = var.size_gb
  type              = var.volume_type
  encrypted         = var.encrypted
  kms_key_id        = var.kms_key_id
  iops              = var.iops
  throughput        = var.throughput

  tags = local.tags
}

# Optionnel : snapshots automatiques basés sur un schedule (à étendre)
# Optionnel : attachement à une instance (l'utilisateur peut le faire après)