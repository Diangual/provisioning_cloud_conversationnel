output "instance_id" {
  description = "Identifiant de l'instance RDS"
  value       = aws_db_instance.this.id
}

output "instance_arn" {
  description = "ARN de l'instance RDS"
  value       = aws_db_instance.this.arn
}

output "endpoint" {
  description = "Point de connexion (adresse + port)"
  value       = aws_db_instance.this.endpoint
}

output "address" {
  description = "Adresse DNS de l'instance"
  value       = aws_db_instance.this.address
}

output "port" {
  description = "Port d'écoute"
  value       = aws_db_instance.this.port
}

output "engine" {
  description = "Moteur de base de données"
  value       = var.engine
}

output "engine_version" {
  description = "Version du moteur"
  value       = var.engine_version
}

output "instance_class" {
  description = "Classe d'instance RDS"
  value       = var.instance_class
}

output "storage_encrypted" {
  description = "Chiffrement du stockage activé ?"
  value       = var.storage_encrypted
}

output "multi_az" {
  description = "Haute disponibilité multi-AZ activée ?"
  value       = var.multi_az
}

output "subnet_group_name" {
  description = "Nom du groupe de sous-réseaux utilisé"
  value       = aws_db_subnet_group.this.name
}