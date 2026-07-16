# Variables for AWS production environment
variable "project_name" {
  type        = string
  description = "Name of the project"
}

variable "environment" {
  type        = string
  description = "Environment name (prod)"
}

variable "region" {
  type        = string
  description = "AWS region"
  default     = "us-east-1"
}

variable "availability_zone" {
  type        = string
  description = "Availability zone"
}

variable "instance_type" {
  type        = string
  description = "EC2 instance type"
  default     = "t3.medium"
}

variable "key_name" {
  type        = string
  description = "AWS key pair name - MUST exist in AWS account"
  validation {
    condition     = length(var.key_name) > 0
    error_message = "key_name must be set - create key pair first: aws ec2 create-key-pair --key-name n8n-prod-key --region us-east-1"
  }
}

variable "allowed_ips" {
  type        = list(string)
  description = "Allowed IP addresses for security group"
  validation {
    condition     = length(var.allowed_ips) > 0
    error_message = "allowed_ips must be specified for production security"
  }
}

variable "vpc_cidr" {
  type        = string
  description = "VPC CIDR block"
  default     = "10.1.0.0/16"
}

variable "subnet_cidr" {
  type        = string
  description = "Subnet CIDR block"
  default     = "10.1.1.0/24"
}

variable "root_volume_size" {
  type        = number
  description = "Root volume size in GB"
  default     = 40
}

variable "root_volume_type" {
  type        = string
  description = "Root volume type"
  default     = "gp3"
}

variable "enable_monitoring" {
  type        = bool
  description = "Enable detailed monitoring"
  default     = true
}

variable "enable_eip" {
  type        = bool
  description = "Enable Elastic IP"
  default     = true
}

variable "domain_name" {
  type        = string
  description = "Domain name for n8n"
  validation {
    condition     = length(var.domain_name) > 0
    error_message = "domain_name is required for production"
  }
}

variable "subdomain" {
  type        = string
  description = "Subdomain for n8n"
  default     = "n8n"
}

variable "ssl_email" {
  type        = string
  description = "Email for SSL certificate renewal notifications"
  validation {
    condition     = can(regex("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", var.ssl_email))
    error_message = "ssl_email must be a valid email address"
  }
}

variable "timezone" {
  type        = string
  description = "Timezone for n8n"
  default     = "UTC"
}

variable "db_password" {
  type        = string
  description = "Database password - CRITICAL: Use environment variable TF_VAR_db_password, never hardcode in production"
  sensitive   = true
  validation {
    condition     = length(var.db_password) >= 12
    error_message = "db_password must be at least 12 characters long for production security"
  }
}

variable "tags" {
  type        = map(string)
  description = "Tags to apply to resources"
  default = {
    Environment = "prod"
  }
}
