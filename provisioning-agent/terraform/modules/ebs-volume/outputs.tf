output "volume_id" {
  description = "ID du volume EBS"
  value       = aws_ebs_volume.this.id
}

output "volume_arn" {
  description = "ARN du volume"
  value       = aws_ebs_volume.this.arn
}

output "availability_zone" {
  description = "Zone de disponibilité"
  value       = aws_ebs_volume.this.availability_zone
}

output "size_gb" {
  description = "Taille en Go"
  value       = aws_ebs_volume.this.size
}

output "volume_type" {
  description = "Type de volume (gp2, gp3, io1, etc.)"
  value       = var.volume_type
}