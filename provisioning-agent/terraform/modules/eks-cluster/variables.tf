variable "cluster_name" {
  description = "Nom du cluster EKS"
  type        = string
}

variable "kubernetes_version" {
  description = "Version Kubernetes (ex: 1.29)"
  type        = string
  default     = "1.29"
}

variable "subnet_ids" {
  description = "Liste des IDs de sous-réseaux pour le cluster (au moins 2 AZ)"
  type        = list(string)
}

variable "security_group_ids" {
  description = "Groupes de sécurité supplémentaires"
  type        = list(string)
  default     = []
}

variable "endpoint_private_access" {
  description = "Activer l'accès privé à l'API"
  type        = bool
  default     = true
}

variable "endpoint_public_access" {
  description = "Activer l'accès public à l'API"
  type        = bool
  default     = false
}

variable "create_node_group" {
  description = "Créer un node group géré par défaut"
  type        = bool
  default     = false
}

variable "node_instance_types" {
  description = "Types d'instances pour les nodes"
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_desired_size" {
  description = "Nombre initial de nodes"
  type        = number
  default     = 2
}

variable "node_min_size" {
  description = "Nombre minimum de nodes"
  type        = number
  default     = 1
}

variable "node_max_size" {
  description = "Nombre maximum de nodes"
  type        = number
  default     = 3
}

variable "node_subnet_ids" {
  description = "Sous-réseaux spécifiques pour les nodes (optionnel)"
  type        = list(string)
  default     = []
}

variable "environment" {
  description = "Environnement (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "requester" {
  description = "Identité demandeur"
  type        = string
  default     = "unknown"
}

variable "tags" {
  description = "Tags additionnels"
  type        = map(string)
  default     = {}
}