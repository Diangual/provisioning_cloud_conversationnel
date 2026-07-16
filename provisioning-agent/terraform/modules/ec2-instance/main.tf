# Module EC2 paramétré — appelé par l'agent avec des variables validées.
# Même principe que le module S3 : on versionne un module, on l'instancie ;
# le module enfant déclare ses required_providers mais NE configure PAS le
# provider (region/credentials vivent dans le root généré par l'agent).
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# AMI Amazon Linux 2023 la plus récente (résolue à l'exécution, pas codée en dur).
data "aws_ami" "al2023" {
  most_recent = true
  owners      = ["amazon"]
  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-x86_64"]
  }
  filter {
    name   = "architecture"
    values = ["x86_64"]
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

resource "aws_instance" "this" {
  count         = var.instance_count
  ami           = data.aws_ami.al2023.id
  instance_type = var.instance_type

  # Chiffrement du volume racine par défaut (bonne pratique).
  root_block_device {
    encrypted = true
  }

  # Impose IMDSv2 (durcissement métadonnées).
  metadata_options {
    http_tokens   = "required"
    http_endpoint = "enabled"
  }

  tags = merge(local.tags, { Name = "${var.name}-${count.index}" })
}
