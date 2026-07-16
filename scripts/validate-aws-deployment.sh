#!/bin/bash

# Pre-deployment validation script for AWS n8n deployment
# Usage: ./scripts/validate-aws-deployment.sh [dev|prod]

set -e

ENVIRONMENT="${1:-dev}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="$ROOT/environments/$ENVIRONMENT/aws"
CHATBOT_DIR="$ROOT/chatbot"
AGENT_DIR="$ROOT/provisioning-agent"

VALIDATIONS_PASSED=0
VALIDATIONS_FAILED=0

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo "======================================================================"
echo -e "${CYAN}AWS Deployment Pre-flight Validation${NC}"
echo "Environment: $ENVIRONMENT"
echo "======================================================================"

test_requirement() {
  local name="$1"
  local test_cmd="$2"
  local failure_msg="$3"
  local critical="${4:-false}"
  
  echo ""
  echo -e "${YELLOW}[TEST]${NC} $name..."
  
  if eval "$test_cmd" &>/dev/null; then
    echo -e "  ${GREEN}✓ PASS${NC}"
    ((VALIDATIONS_PASSED++))
    return 0
  else
    echo -e "  ${RED}✗ FAIL:${NC} $failure_msg"
    ((VALIDATIONS_FAILED++))
    if [ "$critical" = "true" ]; then
      echo -e "${RED}Critical validation failed!${NC}"
      exit 1
    fi
    return 1
  fi
}

# ========== PREREQUISITES ==========
echo ""
echo -e "${BLUE}### PREREQUISITES ###${NC}"

test_requirement \
  "AWS CLI installed" \
  "command -v aws" \
  "AWS CLI not found. Install from: https://aws.amazon.com/cli/" \
  "true"

test_requirement \
  "Terraform installed" \
  "command -v terraform" \
  "Terraform not found. Install from: https://www.terraform.io/downloads" \
  "true"

test_requirement \
  "AWS credentials configured" \
  "aws sts get-caller-identity >/dev/null 2>&1" \
  "AWS credentials not configured. Run: aws configure" \
  "true"

# ========== AWS RESOURCES ==========
echo ""
echo -e "${BLUE}### AWS RESOURCES ###${NC}"

test_requirement \
  "S3 bucket exists (terraform state)" \
  "aws s3 ls s3://n8n-terraform-state/ >/dev/null 2>&1" \
  "S3 bucket 'n8n-terraform-state' not found. Create with: aws s3api create-bucket --bucket n8n-terraform-state --region us-east-1"

test_requirement \
  "DynamoDB table exists (terraform locks)" \
  "aws dynamodb describe-table --table-name terraform-locks >/dev/null 2>&1" \
  "DynamoDB table 'terraform-locks' not found. See AWS_DEPLOYMENT_GUIDE.md for creation steps"

if [ "$ENVIRONMENT" = "dev" ]; then
  test_requirement \
    "EC2 key pair exists (n8n-dev-key)" \
    "aws ec2 describe-key-pairs --key-names n8n-dev-key --region us-east-1 >/dev/null 2>&1" \
    "EC2 key pair 'n8n-dev-key' not found. Create with: aws ec2 create-key-pair --key-name n8n-dev-key --region us-east-1"
fi

if [ "$ENVIRONMENT" = "prod" ]; then
  test_requirement \
    "EC2 key pair exists (n8n-prod-key)" \
    "aws ec2 describe-key-pairs --key-names n8n-prod-key --region us-east-1 >/dev/null 2>&1" \
    "EC2 key pair 'n8n-prod-key' not found. Create with: aws ec2 create-key-pair --key-name n8n-prod-key --region us-east-1"
fi

# ========== TERRAFORM CONFIGURATION ==========
echo ""
echo -e "${BLUE}### TERRAFORM CONFIGURATION ###${NC}"

test_requirement \
  "Terraform directory exists" \
  "[ -d '$TF_DIR' ]" \
  "Terraform directory not found: $TF_DIR"

test_requirement \
  "terraform.tfvars exists" \
  "[ -f '$TF_DIR/terraform.tfvars' ]" \
  "terraform.tfvars not found in $TF_DIR"

tfvars_content=$(cat "$TF_DIR/terraform.tfvars")

test_requirement \
  "tfvars: key_name is not a placeholder" \
  "! echo '$tfvars_content' | grep -qE 'key_name\\s*=\\s*\"(your-|CHANGE|placeholder|example)'" \
  "Update key_name in terraform.tfvars to an actual AWS key pair"

if [ "$ENVIRONMENT" = "prod" ]; then
  test_requirement \
    "tfvars: domain_name is set (prod)" \
    "! echo '$tfvars_content' | grep -qE 'domain_name\\s*=\\s*\"(yourdomain|example|CHANGE)'" \
    "Update domain_name in terraform.tfvars to your actual domain"

  test_requirement \
    "tfvars: allowed_ips is not 0.0.0.0/0 (prod)" \
    "! echo '$tfvars_content' | grep -q '0\\.0\\.0\\.0/0'" \
    "Update allowed_ips in terraform.tfvars to restrict access"

  test_requirement \
    "tfvars: db_password is not CHANGE_ME (prod)" \
    "! echo '$tfvars_content' | grep -q 'CHANGE_ME'" \
    "Change db_password or use: terraform apply -var 'db_password=<secure-password>'"
fi

# ========== APPLICATION CONFIGURATION ==========
echo ""
echo -e "${BLUE}### APPLICATION CONFIGURATION ###${NC}"

test_requirement \
  ".env files exist (agent & chatbot)" \
  "[ -f '$AGENT_DIR/.env' ] && [ -f '$CHATBOT_DIR/.env' ]" \
  "Copy .env.example to .env in provisioning-agent/ and chatbot/"

if [ -f "$AGENT_DIR/.env" ]; then
  agent_env=$(cat "$AGENT_DIR/.env")
  test_requirement \
    "Agent .env: TF_STATE_BUCKET is set" \
    "echo '$agent_env' | grep -qE 'AGENT_TF_STATE_BUCKET=[^=\\s]'" \
    "Set AGENT_TF_STATE_BUCKET in provisioning-agent/.env"
fi

if [ -f "$CHATBOT_DIR/.env" ]; then
  chatbot_env=$(cat "$CHATBOT_DIR/.env")
  test_requirement \
    "Chatbot .env: API key is set" \
    "echo '$chatbot_env' | grep -qE '(MISTRAL_API_KEY|ANTHROPIC_API_KEY)=[^=\\s]'" \
    "Set MISTRAL_API_KEY or ANTHROPIC_API_KEY in chatbot/.env"

  if [ "$ENVIRONMENT" = "prod" ]; then
    test_requirement \
      "Chatbot .env: dispatch_url is set (prod)" \
      "echo '$chatbot_env' | grep -qE 'CHATBOT_DISPATCH_URL=https?://' " \
      "Set CHATBOT_DISPATCH_URL in chatbot/.env to your n8n production URL"
  fi
fi

# ========== TERRAFORM VALIDATION ==========
echo ""
echo -e "${BLUE}### TERRAFORM VALIDATION ###${NC}"

cd "$TF_DIR"

test_requirement \
  "terraform init (initialize backend)" \
  "terraform init -upgrade >/dev/null 2>&1" \
  "terraform init failed. Check credentials and S3 bucket access"

test_requirement \
  "terraform validate" \
  "terraform validate >/dev/null 2>&1" \
  "terraform validate failed. Check syntax in main.tf, variables.tf"

if [ "$ENVIRONMENT" = "prod" ]; then
  test_requirement \
    "terraform plan (dry-run)" \
    "terraform plan -var='db_password=test-password' >/dev/null 2>&1" \
    "terraform plan failed. Review errors above"
else
  test_requirement \
    "terraform plan (dry-run)" \
    "terraform plan >/dev/null 2>&1" \
    "terraform plan failed. Review errors above"
fi

cd - >/dev/null

# ========== SUMMARY ==========
echo ""
echo "======================================================================"
echo -e "${CYAN}VALIDATION SUMMARY${NC}"
echo "======================================================================"

TOTAL=$((VALIDATIONS_PASSED + VALIDATIONS_FAILED))
if [ "$TOTAL" -gt 0 ]; then
  PERCENTAGE=$((VALIDATIONS_PASSED * 100 / TOTAL))
else
  PERCENTAGE=0
fi

echo "✓ Passed: $VALIDATIONS_PASSED"
echo "✗ Failed: $VALIDATIONS_FAILED"
echo "━━━━━━━━━━━━━━━━━━"
echo "Total: $TOTAL tests ($PERCENTAGE% passing)"

if [ "$VALIDATIONS_FAILED" -eq 0 ]; then
  echo ""
  echo -e "${GREEN}✓ ALL VALIDATIONS PASSED - Ready to deploy!${NC}"
  echo ""
  echo -e "${YELLOW}Next steps:${NC}"
  echo "  cd environments/$ENVIRONMENT/aws"
  if [ "$ENVIRONMENT" = "prod" ]; then
    echo "  terraform apply -var 'db_password=<your-secure-password>'"
  else
    echo "  terraform apply"
  fi
  exit 0
else
  echo ""
  echo -e "${RED}✗ VALIDATION FAILED - Fix errors above before deploying${NC}"
  exit 1
fi
