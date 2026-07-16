variable "name" {
  description = "Nom de la VM (et identifiant logique de ressource)"
  type        = string
}

variable "num_cpus" {
  description = "Nombre de vCPU"
  type        = number
  default     = 2
}

variable "memory_mb" {
  description = "Mémoire en Mo"
  type        = number
  default     = 4096
}

variable "disk_gb" {
  description = "Taille du disque principal en Go (>= taille du template)"
  type        = number
  default     = 40
}

# --- Inventaire vCenter (fourni par l'agent depuis sa config) ---
variable "datacenter" {
  description = "Nom du datacenter vSphere"
  type        = string
}

variable "datastore" {
  description = "Nom du datastore"
  type        = string
}

variable "resource_pool" {
  description = "Resource pool (ex: <cluster>/Resources)"
  type        = string
}

variable "network" {
  description = "Réseau (port group)"
  type        = string
  default     = "VM Network"
}

variable "template" {
  description = "Template/VM source à cloner"
  type        = string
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
