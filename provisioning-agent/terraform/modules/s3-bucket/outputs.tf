output "bucket_name" {
  description = "Nom du bucket créé"
  value       = aws_s3_bucket.this.bucket
}

output "bucket_arn" {
  description = "ARN du bucket"
  value       = aws_s3_bucket.this.arn
}

output "region" {
  description = "Région du bucket"
  value       = var.region
}

output "versioning_enabled" {
  description = "État du versioning"
  value       = var.versioning
}
