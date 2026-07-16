variable "name" {
  description = "Nom du bucket S3 (conforme DNS, unique globalement)"
  type        = string
}

variable "region" {
  description = "Région AWS"
  type        = string
}

variable "versioning" {
  description = "Activer le versioning d'objets"
  type        = bool
  default     = false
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
