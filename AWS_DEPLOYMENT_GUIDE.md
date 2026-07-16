# AWS Real Deployment Checklist & Guide

## Overview
This guide provides step-by-step instructions for deploying n8n on AWS with the provisioning agent and chatbot.

---

## Phase 1: Pre-Deployment Requirements

### 1.1 AWS Account & Credentials Setup

```bash
# 1. Create AWS account if you don't have one
# 2. Create IAM user with programmatic access
# 3. Attach policies: AmazonEC2FullAccess, S3FullAccess, DynamoDBFullAccess

# 4. Configure AWS CLI
aws configure
# Enter: Access Key ID, Secret Access Key, Region (us-east-1), Output format (json)

# 5. Verify credentials
aws sts get-caller-identity
```

### 1.2 Create S3 Bucket for Terraform State

```bash
# Create S3 bucket (must have globally unique name)
aws s3api create-bucket \
  --bucket n8n-terraform-state \
  --region us-east-1

# Enable versioning for state backup
aws s3api put-bucket-versioning \
  --bucket n8n-terraform-state \
  --versioning-configuration Status=Enabled

# Enable encryption
aws s3api put-bucket-encryption \
  --bucket n8n-terraform-state \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'

# Block public access
aws s3api put-public-access-block \
  --bucket n8n-terraform-state \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

### 1.3 Create DynamoDB Table for Terraform Locking

```bash
# Create DynamoDB table for state locking
aws dynamodb create-table \
  --table-name terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
  --region us-east-1

# Wait for table to be active
aws dynamodb wait table-exists --table-name terraform-locks --region us-east-1
```

### 1.4 Create EC2 Key Pair

```bash
# For development
aws ec2 create-key-pair \
  --key-name n8n-dev-key \
  --region us-east-1 \
  --query 'KeyMaterial' \
  --output text > ~/.ssh/n8n-dev-key.pem

chmod 600 ~/.ssh/n8n-dev-key.pem

# For production
aws ec2 create-key-pair \
  --key-name n8n-prod-key \
  --region us-east-1 \
  --query 'KeyMaterial' \
  --output text > ~/.ssh/n8n-prod-key.pem

chmod 600 ~/.ssh/n8n-prod-key.pem
```

---

## Phase 2: Environment Configuration

### 2.1 Configure Provisioning Agent (.env)

```bash
cd provisioning-agent

# Copy example to actual .env
cp .env.example .env

# Edit .env with your values
nano .env  # or your preferred editor

# Critical values to set:
# AGENT_AWS_REGION=us-east-1
# AGENT_TF_STATE_BUCKET=n8n-terraform-state
# AGENT_TF_STATE_REGION=us-east-1
# AGENT_TF_LOCK_TABLE=terraform-locks
# AGENT_ALLOW_APPLY=false  # Set to 'true' only for real deployment
```

### 2.2 Configure Chatbot (.env)

```bash
cd chatbot

# Copy example to actual .env
cp .env.example .env

# Edit .env with your values
nano .env  # or your preferred editor

# Critical values to set:
# CHATBOT_MODEL_PROVIDER=mistral  # or claude
# MISTRAL_API_KEY=your-key  # Get from https://console.mistral.ai
# CHATBOT_DISPATCH_URL=http://localhost:5678/webhook/provision  # Update after n8n deployment
```

### 2.3 Configure Terraform Variables

#### For Development:

```bash
cd environments/dev/aws

# terraform.tfvars is already configured with dev defaults
# Update if needed:
# - key_name: Use the key pair you created (n8n-dev-key)
# - allowed_ips: Replace 10.0.0.0/16 with your actual IP if accessing from specific location
# - domain_name: Update to your actual domain (e.g., n8n-dev.example.com)
# - ssl_email: Update to your email
```

#### For Production:

```bash
cd environments/prod/aws

# Edit terraform.tfvars with production values
nano terraform.tfvars

# CRITICAL CHANGES REQUIRED:
# 1. key_name="n8n-prod-key"
# 2. domain_name="your-domain.com"  
# 3. ssl_email="your-email@domain.com"
# 4. allowed_ips = ["YOUR_OFFICE_IP/32"]
# 5. Set a strong password via command line (see Phase 3)
```

---

## Phase 3: Terraform Deployment

### 3.1 Development Deployment (Planning Phase)

```bash
cd environments/dev/aws

# Initialize Terraform (first time only)
terraform init

# Validate configuration
terraform validate

# Generate plan (review changes before applying)
terraform plan -out=tfplan

# Apply changes (creates actual AWS resources)
terraform apply tfplan

# Save outputs
terraform output > outputs.json
```

### 3.2 Production Deployment (with Safety Checks)

```bash
cd environments/prod/aws

# Initialize with S3 backend
terraform init

# Validate configuration
terraform validate

# SAFETY: Dry-run first
terraform plan -out=tfplan -var="db_password=$(openssl rand -base64 32)"

# Review the plan carefully!
# If everything looks good:
terraform apply tfplan -var="db_password=$(openssl rand -base64 32)"

# Save outputs and credentials
terraform output > outputs.json
terraform output -json db_password > db_password.json
```

### 3.3 Verify Deployment

```bash
# Get EC2 instance details
aws ec2 describe-instances \
  --filters "Name=tag:Environment,Values=prod" \
  --query 'Reservations[0].Instances[0].[InstanceId,PublicIpAddress,PrivateIpAddress]' \
  --region us-east-1

# SSH into instance
ssh -i ~/.ssh/n8n-prod-key.pem ec2-user@<PUBLIC_IP>

# Check n8n status (on instance)
docker ps
docker logs -f n8n-n8n-1
```

---

## Phase 4: Post-Deployment Configuration

### 4.1 DNS Configuration

Once EC2 instance is running:

```bash
# 1. Get the Elastic IP from Terraform output
terraform output instance_public_ip

# 2. In your DNS provider (Route53, GoDaddy, etc.):
# Create A record:
#   n8n.example.com -> <ELASTIC_IP>
# Create CNAME record:
#   n8n-dev.example.com -> n8n.example.com

# 3. Verify DNS
nslookup n8n.example.com
dig n8n.example.com
```

### 4.2 n8n Access

```bash
# Once DNS is active, access:
# https://n8n.example.com (or http://<IP>:5678 initially)

# First login - set admin password
# Configure workflow for provisioning agent
```

### 4.3 Update Chatbot Dispatch URL

```bash
cd chatbot

# Update .env with your n8n URL
CHATBOT_DISPATCH_URL=https://n8n.example.com/webhook/provision

# Restart chatbot service
systemctl restart chatbot  # or your deployment method
```

---

## Phase 5: Provisioning Agent Configuration

### 5.1 Enable Real Provisioning (PRODUCTION ONLY)

```bash
# WARNING: This allows the agent to create real AWS resources
# Only set this AFTER thorough testing in development

export AGENT_ALLOW_APPLY=true

# Or update .env:
# AGENT_ALLOW_APPLY=true
```

### 5.2 Test Provisioning Workflow

```bash
# 1. Start the provisioning agent
cd provisioning-agent
python -m uvicorn app.main:app --port 8088

# 2. Use the chatbot to submit a provisioning request
cd chatbot
python -m uvicorn app.main:app --port 8090

# 3. Monitor the workflow
# Check agent logs: http://localhost:8088/v1/jobs/{job_id}
# Check n8n execution: https://n8n.example.com/executions
```

---

## Troubleshooting

### Terraform State Lock Issues

```bash
# If state is locked (caused by interrupted apply):
terraform force-unlock <LOCK_ID>

# List current locks:
aws dynamodb scan --table-name terraform-locks --region us-east-1
```

### EC2 Instance Not Starting

```bash
# Check EC2 status
aws ec2 describe-instance-status --instance-ids <INSTANCE_ID>

# View user-data logs
aws ec2 get-console-output --instance-id <INSTANCE_ID>

# SSH and check:
ssh -i ~/.ssh/n8n-prod-key.pem ec2-user@<IP>
tail -f /var/log/cloud-init-output.log
```

### n8n Not Accessible

```bash
# Check security group
aws ec2 describe-security-groups --filters "Name=tag:Name,Values=n8n-*"

# Check if port 5678 is open
curl -v http://<IP>:5678/healthz

# SSH and check Docker
ssh -i ~/.ssh/n8n-prod-key.pem ec2-user@<IP>
sudo docker ps
sudo docker logs n8n-n8n-1
```

### Agent Can't Access S3 State Bucket

```bash
# Verify bucket exists and is accessible
aws s3 ls s3://n8n-terraform-state/

# Check IAM permissions
aws iam get-role-policy --role-name <ROLE_NAME> --policy-name <POLICY_NAME>

# Add policy if needed
aws iam attach-user-policy \
  --user-name <USER_NAME> \
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
```

---

## Cleanup & Cost Management

### Delete Resources (When Done Testing)

```bash
# WARNING: This will DELETE all resources created by Terraform
cd environments/prod/aws

terraform destroy -var="db_password=$(openssl rand -base64 32)"

# Alternatively, destroy specific resources
terraform destroy -target=module.aws_ec2 -var="db_password=dummy"
```

### Cost Estimation

```bash
# See estimated costs before applying
terraform plan -out=tfplan
# The output shows resource count and types
# Use AWS pricing calculator: https://calculator.aws/

# Example monthly cost (rough estimate):
# - t3.medium EC2: $30/month
# - EBS volume (40GB): $2-3/month
# - Data transfer: $0-10/month
# - S3 state storage: <$1/month
# TOTAL: ~$35-45/month
```

### Monitor Costs

```bash
# Use AWS Cost Explorer
# Or set up billing alerts:
aws cloudwatch put-metric-alarm \
  --alarm-name high-bill-alert \
  --alarm-description "Alert when bill exceeds threshold" \
  --metric-name EstimatedCharges \
  --namespace AWS/Billing \
  --statistic Maximum \
  --period 86400 \
  --threshold 100 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 1
```

---

## Security Best Practices

1. **Credentials Management:**
   - Never commit `.env` files to version control
   - Use `.gitignore` to exclude: `.env`, `*.tfvars`, `outputs.json`
   - Rotate credentials regularly
   - Use AWS Secrets Manager for production secrets

2. **Network Security:**
   - Restrict `allowed_ips` to specific CIDR ranges
   - Use security groups to limit port access
   - Enable VPC flow logs for monitoring
   - Consider using VPN for production access

3. **Terraform State:**
   - Keep state files in encrypted S3 bucket
   - Enable versioning on state bucket
   - Use DynamoDB for state locking
   - Restrict IAM permissions to state bucket

4. **EC2 Instance:**
   - Keep OS patches up to date
   - Run intrusion detection
   - Monitor CloudWatch logs
   - Use Systems Manager Session Manager instead of SSH when possible

---

## Support & Documentation

- Terraform: https://www.terraform.io/docs
- AWS CLI: https://docs.aws.amazon.com/cli/
- n8n: https://docs.n8n.io/
- Provisioning Agent: See `provisioning-agent/README.md`
- Chatbot: See `chatbot/README.md`
