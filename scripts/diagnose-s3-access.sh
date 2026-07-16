#!/bin/bash

# AWS S3 Access Diagnostics - Linux/Mac version

BUCKET="${1:-prov-agent-tfstate-894759051516}"
REGION="${2:-eu-west-1}"

echo "======================================================================"
echo "AWS S3 Access Diagnostics"
echo "======================================================================"

# 1. Check AWS CLI
echo ""
echo "[1/6] Checking AWS CLI..."
if command -v aws &> /dev/null; then
  VERSION=$(aws --version)
  echo "  ✓ AWS CLI: $VERSION"
else
  echo "  ✗ AWS CLI not found"
  exit 1
fi

# 2. Check current credentials
echo ""
echo "[2/6] Checking AWS credentials..."
if IDENTITY=$(aws sts get-caller-identity --region "$REGION" 2>&1); then
  ACCOUNT=$(echo "$IDENTITY" | grep -o '"Account": "[^"]*"' | cut -d'"' -f4)
  ARN=$(echo "$IDENTITY" | grep -o '"Arn": "[^"]*"' | cut -d'"' -f4)
  echo "  ✓ AWS Account: $ACCOUNT"
  echo "  ✓ AWS User/Role: $ARN"
else
  echo "  ✗ Cannot access AWS STS: $IDENTITY"
  echo "  ⚠️  Make sure to set AWS credentials:"
  echo "      export AWS_ACCESS_KEY_ID=your-key"
  echo "      export AWS_SECRET_ACCESS_KEY=your-secret"
  exit 1
fi

# 3. Check bucket existence
echo ""
echo "[3/6] Checking S3 bucket existence..."
if aws s3 ls "s3://$BUCKET" --region "$REGION" &> /dev/null; then
  echo "  ✓ Bucket '$BUCKET' exists and is accessible"
  echo "  Contents (first 10 objects):"
  aws s3 ls "s3://$BUCKET" --region "$REGION" --recursive 2>&1 | head -10 | sed 's/^/    /'
else
  ERROR=$(aws s3 ls "s3://$BUCKET" --region "$REGION" 2>&1)
  if echo "$ERROR" | grep -q "NoSuchBucket"; then
    echo "  ✗ Bucket '$BUCKET' does not exist"
    echo "  💡 Create it with:"
    echo "      aws s3api create-bucket --bucket $BUCKET --region $REGION --create-bucket-configuration LocationConstraint=$REGION"
  elif echo "$ERROR" | grep -q "AccessDenied\|403"; then
    echo "  ✗ Access Denied (403) to bucket '$BUCKET'"
    echo "  💡 Check IAM permissions - user needs s3:GetObject, s3:PutObject, s3:ListBucket"
  else
    echo "  ✗ Error accessing bucket: $ERROR"
  fi
fi

# 4. Test S3 operations
echo ""
echo "[4/6] Testing S3 operations..."
echo "  Testing s3:PutObject..."
TEST_FILE=".test-s3-access-$RANDOM.txt"
if echo "test content" | aws s3 cp - "s3://$BUCKET/$TEST_FILE" --region "$REGION" &> /dev/null; then
  echo "    ✓ s3:PutObject works"
else
  echo "    ✗ s3:PutObject failed"
fi

echo "  Testing s3:GetObject..."
if aws s3 cp "s3://$BUCKET/$TEST_FILE" - --region "$REGION" &> /dev/null; then
  echo "    ✓ s3:GetObject works"
else
  echo "    ✗ s3:GetObject failed"
fi

echo "  Testing s3:DeleteObject..."
if aws s3 rm "s3://$BUCKET/$TEST_FILE" --region "$REGION" &> /dev/null; then
  echo "    ✓ s3:DeleteObject works"
else
  echo "    ✗ s3:DeleteObject failed"
fi

# 5. Check Terraform state files
echo ""
echo "[5/6] Checking Terraform state files..."
if STATES=$(aws s3 ls "s3://$BUCKET/provisioned/" --region "$REGION" --recursive 2>&1); then
  if [ -z "$STATES" ]; then
    echo "  ℹ️  No Terraform state files yet (will be created on first provisioning)"
  else
    echo "  ✓ Found terraform.tfstate files:"
    echo "$STATES" | sed 's/^/    /'
  fi
else
  echo "  ℹ️  No provisioned/ prefix yet (normal if first-time)"
fi

# 6. Check DynamoDB locks table
echo ""
echo "[6/6] Checking DynamoDB locks table..."
LOCK_TABLE="terraform-locks"
if aws dynamodb describe-table --table-name "$LOCK_TABLE" --region "$REGION" &> /dev/null; then
  echo "  ✓ DynamoDB table '$LOCK_TABLE' exists"
else
  echo "  ℹ️  DynamoDB locks table not configured (optional, but recommended)"
  echo "  💡 Create it with:"
  echo "      aws dynamodb create-table --table-name $LOCK_TABLE \\"
  echo "        --attribute-definitions AttributeName=LockID,AttributeType=S \\"
  echo "        --key-schema AttributeName=LockID,KeyType=HASH \\"
  echo "        --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \\"
  echo "        --region $REGION"
fi

# Summary
echo ""
echo "======================================================================"
echo "DIAGNOSTICS COMPLETE"
echo "======================================================================"

echo ""
echo "📋 Next steps:"
echo "  1. If bucket doesn't exist: Create it with the command above"
echo "  2. If access denied: Update IAM policy to allow S3 access"
echo "  3. If credentials missing: Set AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY"
echo "  4. Then retry provisioning with 'dry_run=true' first"

echo ""
echo "💡 Required IAM permissions:"
cat << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::prov-agent-tfstate-894759051516",
        "arn:aws:s3:::prov-agent-tfstate-894759051516/*"
      ]
    }
  ]
}
EOF
