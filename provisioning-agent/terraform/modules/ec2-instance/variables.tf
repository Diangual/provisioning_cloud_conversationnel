variable "name" {
  description = "Nom logique du déploiement (sert d'identifiant de ressource / préfixe de tag Name)"
  type        = string
}

variable "region" {
  description = "Région AWS"
  type        = string
}

variable "instance_type" {
  description = "Type d'instance EC2 (ex: t3.micro)"
  type        = string
}

variable "instance_count" {
  description = "Nombre d'instances à créer (`count` est un mot réservé Terraform)"
  type        = number
  default     = 1
}

variable "environment" {
  description = "Environnement logique (dev/prod)"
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
