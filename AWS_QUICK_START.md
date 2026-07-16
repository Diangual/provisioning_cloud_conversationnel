# AWS Real Deployment - Quick Start Guide

## 🚀 Start Here

This project has been corrected and is now ready for **real AWS deployment**. This guide will help you get started quickly.

---

## 📋 What Was Fixed?

- ✅ **Terraform Configurations** - Secured credentials, added validation
- ✅ **Application Config** - Updated dispatch URLs, state bucket configuration  
- ✅ **Security** - Removed hardcoded passwords, restricted access
- ✅ **Documentation** - Added comprehensive deployment guide and examples
- ✅ **Validation** - Created automated pre-flight check scripts

**See `DEPLOYMENT_CORRECTIONS_SUMMARY.md` for detailed changes.**

---

## ⚡ Quick Start (5 minutes)

### Step 1: Validate Prerequisites

**On Windows (PowerShell):**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\scripts\validate-aws-deployment.ps1 -Environment dev
```

**On Linux/Mac (Bash):**
```bash
bash ./scripts/validate-aws-deployment.sh dev
```

### Step 2: Configure Your Environment

```bash
# Copy example files
cp provisioning-agent/.env.example provisioning-agent/.env
cp chatbot/.env.example chatbot/.env

# Fill in your API keys and configuration
nano provisioning-agent/.env
nano chatbot/.env
```

### Step 3: Deploy to AWS (Development)

```bash
cd environments/dev/aws
terraform init
terraform plan
terraform apply
```

---

## 📚 Complete Documentation

| Document | Purpose |
|----------|---------|
| [AWS_DEPLOYMENT_GUIDE.md](AWS_DEPLOYMENT_GUIDE.md) | **📖 READ THIS FIRST** - Complete step-by-step deployment guide |
| [DEPLOYMENT_CORRECTIONS_SUMMARY.md](DEPLOYMENT_CORRECTIONS_SUMMARY.md) | What was changed and why |
| [environments/dev/aws/README.md](environments/dev/aws/README.md) | Development environment details |
| [environments/prod/aws/README.md](environments/prod/aws/README.md) | Production environment details |
| [provisioning-agent/README.md](provisioning-agent/README.md) | Provisioning agent documentation |
| [chatbot/README.md](chatbot/README.md) | Chatbot documentation |

---

## 🔑 Required AWS Resources (Create First!)

Before deploying, create these AWS resources:

```bash
# 1. S3 bucket for Terraform state
aws s3api create-bucket \
  --bucket n8n-terraform-state \
  --region us-east-1

# 2. DynamoDB table for state locking
aws dynamodb create-table \
  --table-name terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
  --region us-east-1

# 3. EC2 key pairs
aws ec2 create-key-pair --key-name n8n-dev-key --region us-east-1 > ~/.ssh/n8n-dev-key.pem
chmod 600 ~/.ssh/n8n-dev-key.pem

aws ec2 create-key-pair --key-name n8n-prod-key --region us-east-1 > ~/.ssh/n8n-prod-key.pem
chmod 600 ~/.ssh/n8n-prod-key.pem
```

**See [AWS_DEPLOYMENT_GUIDE.md](AWS_DEPLOYMENT_GUIDE.md) Phase 1 for detailed instructions.**

---

## ⚙️ Environment Configuration

### Development Environment

```bash
# File: provisioning-agent/.env
AGENT_TF_STATE_BUCKET=n8n-terraform-state
AGENT_TF_STATE_REGION=us-east-1
AGENT_TF_LOCK_TABLE=terraform-locks
AGENT_ALLOW_APPLY=false  # Keep false for development

# File: chatbot/.env
MISTRAL_API_KEY=your-api-key  # Get from https://console.mistral.ai
CHATBOT_DISPATCH_URL=http://localhost:5678/webhook/provision

# File: environments/dev/aws/terraform.tfvars
key_name = "n8n-dev-key"  # Your EC2 key pair
domain_name = "example.dev.local"
```

### Production Environment

```bash
# File: provisioning-agent/.env
AGENT_ALLOW_APPLY=true  # ONLY after successful dev testing!

# File: chatbot/.env  
CHATBOT_DISPATCH_URL=https://n8n.example.com/webhook/provision  # Your production URL

# File: environments/prod/aws/terraform.tfvars
key_name = "n8n-prod-key"
domain_name = "n8n.example.com"  # Your actual domain
allowed_ips = ["YOUR_OFFICE_IP/32"]  # Restrict access
```

---

## 🧪 Deployment Workflow

### Phase 1: Pre-Flight Checks (5 min)

```bash
# Run validation script
./scripts/validate-aws-deployment.ps1 -Environment dev  # Windows
bash ./scripts/validate-aws-deployment.sh dev           # Linux/Mac

# Fix any issues reported
```

### Phase 2: Development Deployment (15 min)

```bash
cd environments/dev/aws
terraform init      # Initialize
terraform plan      # Review changes
terraform apply     # Create resources
```

### Phase 3: Test in Development (30 min)

- Access n8n at: `http://<ELASTIC_IP>:5678`
- Test provisioning agent
- Test chatbot integration

### Phase 4: Production Deployment (20 min)

```bash
cd environments/prod/aws
terraform init
terraform plan -var="db_password=$(openssl rand -base64 32)"
terraform apply -var="db_password=$(openssl rand -base64 32)"
```

### Phase 5: Post-Deployment (30 min)

- Configure DNS
- Set up SSL certificate
- Enable monitoring
- Configure backups

**See [AWS_DEPLOYMENT_GUIDE.md](AWS_DEPLOYMENT_GUIDE.md) for detailed steps in each phase.**

---

## 🔒 Security Reminders

1. **Never commit .env files** - Add to .gitignore
2. **Use strong passwords** - Minimum 12 characters
3. **Restrict security groups** - Don't use 0.0.0.0/0 in production
4. **Rotate credentials** - Change regularly
5. **Enable state encryption** - Already configured
6. **Backup state files** - S3 versioning enabled

---

## 📊 Costs

Approximate monthly cost for production:

| Resource | Cost |
|----------|------|
| t3.medium EC2 | ~$30/mo |
| EBS volume (40GB gp3) | ~$3/mo |
| Elastic IP | ~$3/mo |
| Data transfer | ~$5/mo |
| S3 state storage | <$1/mo |
| DynamoDB locks | <$1/mo |
| **TOTAL** | **~$40-45/mo** |

---

## ✅ Validation Checklist

Before deploying to production:

- [ ] All validation tests pass
- [ ] AWS credentials configured
- [ ] S3 bucket created and encrypted
- [ ] DynamoDB table created
- [ ] EC2 key pairs created
- [ ] Domain name registered
- [ ] .env files configured (not committed)
- [ ] terraform.tfvars values reviewed
- [ ] Development deployment tested
- [ ] Chatbot integration working
- [ ] Provisioning agent tested
- [ ] Backup strategy defined
- [ ] Monitoring configured
- [ ] SSL certificate ready
- [ ] Team trained on operations

---

## 🆘 Troubleshooting

### Terraform Init Fails
```bash
# Check S3 bucket access
aws s3 ls s3://n8n-terraform-state/

# Check credentials
aws sts get-caller-identity
```

### EC2 Instance Doesn't Start
```bash
# Check status
aws ec2 describe-instance-status --instance-ids <ID>

# View logs
aws ec2 get-console-output --instance-id <ID>
```

### n8n Not Accessible
```bash
# Check security group
aws ec2 describe-security-groups --filters Name=tag:Name,Values=n8n-*

# SSH and check Docker
ssh -i ~/.ssh/n8n-prod-key.pem ec2-user@<IP>
sudo docker ps
sudo docker logs n8n-n8n-1
```

**See [AWS_DEPLOYMENT_GUIDE.md](AWS_DEPLOYMENT_GUIDE.md) Troubleshooting section for more.**

---

## 📞 Support & Resources

- **Terraform Docs:** https://www.terraform.io/docs
- **AWS CLI:** https://docs.aws.amazon.com/cli/
- **n8n Docs:** https://docs.n8n.io/
- **AWS Pricing:** https://aws.amazon.com/pricing/

---

## 🎯 Next Steps

1. **Read** [AWS_DEPLOYMENT_GUIDE.md](AWS_DEPLOYMENT_GUIDE.md) completely
2. **Create** AWS resources (S3, DynamoDB, key pairs)
3. **Configure** .env files
4. **Run** validation script
5. **Deploy** to development environment
6. **Test** all workflows
7. **Deploy** to production

---

**Status:** ✅ Ready for AWS Deployment  
**Last Updated:** 2025-01-04

🚀 Good luck with your deployment!
