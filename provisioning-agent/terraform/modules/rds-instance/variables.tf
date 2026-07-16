# Variables obligatoires
variable "identifier" {
  description = "Nom unique de l'instance RDS (ex: myapp-db)"
  type        = string
}

variable "engine" {
  description = "Moteur de base de données (postgres, mysql, etc.)"
  type        = string
}

variable "engine_version" {
  description = "Version du moteur (ex: 15.3 pour PostgreSQL)"
  type        = string
}

variable "instance_class" {
  description = "Classe d'instance RDS (ex: db.t3.micro)"
  type        = string
}

variable "db_name" {
  description = "Nom de la base de données initiale"
  type        = string
}

variable "username" {
  description = "Nom d'utilisateur administrateur"
  type        = string
  sensitive   = true
}

variable "password" {
  description = "Mot de passe administrateur"
  type        = string
  sensitive   = true
}

variable "subnet_ids" {
  description = "Liste des IDs de sous-réseaux (au moins 2 si multi-AZ)"
  type        = list(string)
}

variable "vpc_security_group_ids" {
  description = "Liste des IDs de groupes de sécurité VPC"
  type        = list(string)
}

# Variables optionnelles avec valeurs par défaut
variable "allocated_storage" {
  description = "Stockage alloué en Go (5-16384)"
  type        = number
  default     = 20
}

variable "max_allocated_storage" {
  description = "Stockage maximum pour l'autoscaling (0 = désactivé)"
  type        = number
  default     = 100
}

variable "storage_type" {
  description = "Type de stockage (gp2, gp3, io1)"
  type        = string
  default     = "gp3"
}

variable "storage_encrypted" {
  description = "Chiffrement du stockage au repos"
  type        = bool
  default     = true
}

variable "kms_key_id" {
  description = "Clé KMS pour le chiffrement (laisse vide pour utiliser la clé AWS par défaut)"
  type        = string
  default     = null
}

variable "backup_retention_period" {
  description = "Nombre de jours de conservation des sauvegardes (0 = désactivé)"
  type        = number
  default     = 7
}

variable "backup_window" {
  description = "Plage horaire des sauvegardes (format HH:MM-HH:MM)"
  type        = string
  default     = "03:00-04:00"
}

variable "maintenance_window" {
  description = "Plage de maintenance (format ddd:HH:MM-ddd:HH:MM)"
  type        = string
  default     = "sun:04:00-sun:05:00"
}

variable "multi_az" {
  description = "Activer le déploiement multi-AZ (haute disponibilité)"
  type        = bool
  default     = false
}

variable "publicly_accessible" {
  description = "Rendre l'instance accessible depuis Internet"
  type        = bool
  default     = false
}

variable "skip_final_snapshot" {
  description = "Sauter le snapshot final lors de la destruction"
  type        = bool
  default     = false
}

variable "final_snapshot_identifier" {
  description = "Nom du snapshot final (si skip_final_snapshot = false)"
  type        = string
  default     = null
}

variable "deletion_protection" {
  description = "Protéger l'instance contre la suppression accidentelle"
  type        = bool
  default     = true
}

variable "cloudwatch_logs_exports" {
  description = "Types de logs à envoyer vers CloudWatch (postgresql, upgrade, etc.)"
  type        = list(string)
  default     = []
}

variable "parameter_group_family" {
  description = "Famille du groupe de paramètres (ex: postgres15)"
  type        = string
  default     = "postgres15"
}

variable "parameter_group_name" {
  description = "Nom d'un groupe de paramètres existant (si null, un nouveau est créé)"
  type        = string
  default     = null
}

variable "parameters" {
  description = "Liste de paramètres à appliquer (pour le groupe dynamique)"
  type = list(object({
    name         = string
    value        = string
    apply_method = optional(string, "immediate")
  }))
  default = []
}

variable "subnet_group_name" {
  description = "Nom d'un groupe de sous-réseaux existant (si null, un nouveau est créé)"
  type        = string
  default     = null
}

variable "environment" {
  description = "Environnement logique (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "requester" {
  description = "Identité de l'utilisateur ayant demandé la ressource (audit)"
  type        = string
  default     = "unknown"
}

variable "tags" {
  description = "Tags additionnels"
  type        = map(string)
  default     = {}
}