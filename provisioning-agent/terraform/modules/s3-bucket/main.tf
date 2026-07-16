# Module S3 paramétré — appelé par l'agent avec des variables validées.
# Pas de génération de HCL à la volée : on versionne un module, on l'instancie.
#
# NB: un module enfant déclare ses required_providers mais NE configure PAS le
# provider (pas de bloc `provider "aws"`). La config du provider (region,
# credentials) vit dans le root généré par l'agent — best practice Terraform.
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
    ManagedBy   = "provisioning-agent"
    Environment = var.environment
    Requester   = var.requester
  })
}

resource "aws_s3_bucket" "this" {
  bucket = var.name
  tags   = local.tags
}

resource "aws_s3_bucket_versioning" "this" {
  bucket = aws_s3_bucket.this.id
  versioning_configuration {
    status = var.versioning ? "Enabled" : "Suspended"
  }
}

# Bonne pratique : chiffrement au repos par défaut + blocage de l'accès public.
resource "aws_s3_bucket_server_side_encryption_configuration" "this" {
  bucket = aws_s3_bucket.this.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "this" {
  bucket                  = aws_s3_bucket.this.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
