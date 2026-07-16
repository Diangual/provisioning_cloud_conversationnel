output "cluster_name" {
  description = "Nom du cluster EKS"
  value       = aws_eks_cluster.this.name
}

output "cluster_arn" {
  description = "ARN du cluster EKS"
  value       = aws_eks_cluster.this.arn
}

output "cluster_endpoint" {
  description = "Endpoint de l'API Kubernetes"
  value       = aws_eks_cluster.this.endpoint
}

output "cluster_certificate_authority" {
  description = "Autorité de certification du cluster"
  value       = aws_eks_cluster.this.certificate_authority[0].data
}

output "cluster_version" {
  description = "Version Kubernetes"
  value       = aws_eks_cluster.this.version
}

output "node_group_name" {
  description = "Nom du node group créé (si create_node_group = true)"
  value       = var.create_node_group ? aws_eks_node_group.managed[0].node_group_name : null
}