output "instance_ids" {
  description = "IDs des instances créées"
  value       = aws_instance.this[*].id
}

output "private_ips" {
  description = "IPs privées des instances"
  value       = aws_instance.this[*].private_ip
}

output "public_ips" {
  description = "IPs publiques des instances (si attribuées)"
  value       = aws_instance.this[*].public_ip
}

output "instance_count" {
  description = "Nombre d'instances"
  value       = var.instance_count
}

output "instance_type" {
  description = "Type d'instance"
  value       = var.instance_type
}

output "ami_id" {
  description = "AMI utilisée (Amazon Linux 2023 résolue à l'exécution)"
  value       = data.aws_ami.al2023.id
}

output "region" {
  description = "Région"
  value       = var.region
}
