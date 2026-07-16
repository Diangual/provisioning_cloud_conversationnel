# Outputs for AWS production environment
output "n8n_url" {
  description = "URL to access n8n"
  value       = module.n8n_common.n8n_url
  sensitive   = false
}

output "instance_public_ip" {
  description = "Public IP of the EC2 instance"
  value       = module.aws_ec2.public_ip
  sensitive   = true
}

output "instance_private_ip" {
  description = "Private IP of the EC2 instance"
  value       = module.aws_ec2.private_ip
  sensitive   = true
}

output "ssh_command" {
  description = "SSH command to connect to the instance"
  value       = module.aws_ec2.ssh_connection_command
  sensitive   = true
}

output "instance_id" {
  description = "ID of the EC2 instance"
  value       = module.aws_ec2.instance_id
}

output "vpc_id" {
  description = "ID of the VPC"
  value       = module.aws_ec2.vpc_id
}

output "subnet_id" {
  description = "ID of the subnet"
  value       = module.aws_ec2.subnet_id
}

output "security_group_id" {
  description = "ID of the security group"
  value       = module.aws_ec2.security_group_id
}

output "cloudwatch_log_group_name" {
  description = "Name of the CloudWatch log group"
  value       = module.aws_ec2.cloudwatch_log_group_name
}

output "terraform_state_file_info" {
  description = "Information about where Terraform state is stored"
  value       = "State should be stored in S3 backend (see main.tf for configuration)"
}

output "deployment_checklist" {
  description = "Post-deployment checklist"
  value = [
    "1. Verify EC2 instance is running: aws ec2 describe-instances --instance-ids ${module.aws_ec2.instance_id}",
    "2. SSH into instance and verify n8n is running: ssh -i <key.pem> ec2-user@${module.aws_ec2.public_ip}",
    "3. Access n8n at: ${module.n8n_common.n8n_url}",
    "4. Configure DNS records for domain: ${var.domain_name}",
    "5. Monitor CloudWatch logs: ${module.aws_ec2.cloudwatch_log_group_name}"
  ]
}
