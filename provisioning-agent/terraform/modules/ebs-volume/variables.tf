variable "name" {
  description = "Nom logique du volume"
  type        = string
}

variable "availability_zone" {
  description = "Zone de disponibilité (ex: eu-west-1a)"
  type        = string
}

variable "size_gb" {
  description = "Taille en Go (min 1, max 16384 selon type)"
  type        = number
  default     = 10
}

variable "volume_type" {
  description = "Type de volume (standard, gp2, gp3, io1, io2, sc1, st1)"
  type        = string
  default     = "gp3"
}

variable "encrypted" {
  description = "Chiffrement au repos"
  type        = bool
  default     = true
}

variable "kms_key_id" {
  description = "Clé KMS pour chiffrement (null = clé par défaut)"
  type        = string
  default     = null
}

variable "iops" {
  description = "IOPS provisionnées (requis pour io1/io2)"
  type        = number
  default     = null
}

variable "throughput" {
  description = "Débit en MB/s (pour gp3)"
  type        = number
  default     = null
}

variable "environment" {
  description = "Environnement"
  type        = string
  default     = "dev"
}

variable "requester" {
  description = "Demandeur"
  type        = string
  default     = "unknown"
}

variable "tags" {
  description = "Tags additionnels"
  type        = map(string)
  default     = {}
}