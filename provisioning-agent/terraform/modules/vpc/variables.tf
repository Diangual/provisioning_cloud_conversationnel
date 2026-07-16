variable "name" {
  description = "Nom du VPC"
  type        = string
}

variable "cidr_block" {
  description = "CIDR principal du VPC (ex: 10.0.0.0/16)"
  type        = string
}

variable "public_subnet_cidrs" {
  description = "Liste des CIDRs pour les sous-réseaux publics"
  type        = list(string)
}

variable "private_subnet_cidrs" {
  description = "Liste des CIDRs pour les sous-réseaux privés"
  type        = list(string)
}

variable "availability_zones" {
  description = "Liste des zones de disponibilité (ex: ['eu-west-1a', 'eu-west-1b'])"
  type        = list(string)
}

variable "enable_dns_support" {
  type    = bool
  default = true
}

variable "enable_dns_hostnames" {
  type    = bool
  default = true
}

variable "create_igw" {
  description = "Créer un Internet Gateway et une route par défaut"
  type        = bool
  default     = true
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "requester" {
  type    = string
  default = "unknown"
}

variable "tags" {
  type    = map(string)
  default = {}
}