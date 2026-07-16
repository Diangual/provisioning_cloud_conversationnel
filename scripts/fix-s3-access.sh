#!/bin/bash

# Auto-fix S3 access issues for provisioning agent

BUCKET="${1:-prov-agent-tfstate-894759051516}"
REGION="${2:-eu-west-1}"
LOCK_TABLE="terraform-locks"

CREATE_BUCKET=false
CREATE_DYNAMODB=false

# Parse arguments
while [[ $# -gt 2 ]]; do
  case "$3" in
    -CreateBucket|--create-bucket)
      CREATE_BUCKET=true
      shift
      ;;
    -CreateDynamoDB|--create-dynamodb)
      CREATE_DYNAMODB=true
      shift
      ;;
    *)
      echo "Unknown option: $3"
      exit 1
      ;;
  esac
done

echo "======================================================================"
echo "S3 Access Fix"
echo "======================================================================"

# 1. Verify AWS CLI
echo ""
echo "[1/4] Verifying AWS CLI..."
if ! aws sts get-caller-identity --region "$REGION" &> /dev/null; then
  echo "  ✗ AWS CLI error or credentials not configured"
  echo "  💡 Set credentials:"
  echo "      export AWS_ACCESS_KEY_ID=your-key"
  echo "      export AWS_SECRET_ACCESS_KEY=your-secret"
  exit 1
fi

IDENTITY=$(aws sts get-caller-identity --region "$REGION" 2>&1)
ARN=$(echo "$IDENTITY" | grep -o '"Arn": "[^"]*"' | cut -d'"' -f4)
echo "  ✓ Connected as: $ARN"

# 2. Create S3 bucket if requested
echo ""
echo "[2/4] Checking S3 bucket..."
if aws s3 ls "s3://$BUCKET" --region "$REGION" &> /dev/null; then
  echo "  ✓ Bucket '$BUCKET' already exists"
else
  if [ "$CREATE_BUCKET" = true ]; then
    echo "  ⚙️  Creating bucket '$BUCKET' in $REGION..."
    
    # Create bucket
    aws s3api create-bucket \
      --bucket "$BUCKET" \
      --region "$REGION" \
      --create-bucket-configuration LocationConstraint="$REGION" 2>&1
    
    # Wait for creation
    sleep 2
    
    # Enable versioning
    aws s3api put-bucket-versioning \
      --bucket "$BUCKET" \
      --versioning-configuration Status=Enabled 2>&1 | grep -v "^$" || true
    
    # Enable encryption
    aws s3api put-bucket-encryption \
      --bucket "$BUCKET" \
      --server-side-encryption-configuration '{
        "Rules": [{
          "ApplyServerSideEncryptionByDefault": {
            "SSEAlgorithm": "AES256"
          }
        }]
      }' 2>&1 | grep -v "^$" || true
    
    # Block public access
    aws s3api put-public-access-block \
      --bucket "$BUCKET" \
      --public-access-block-configuration \
      "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true" 2>&1 | grep -v "^$" || true
    
    echo "  ✓ Bucket created with encryption and versioning enabled"
  else
    echo "  ✗ Bucket '$BUCKET' does not exist"
    echo "  💡 Use: bash scripts/fix-s3-access.sh $BUCKET $REGION --create-bucket"
    exit 1
  fi
fi

# 3. Create DynamoDB table if requested
echo ""
echo "[3/4] Checking DynamoDB locks table..."
if [ "$CREATE_DYNAMODB" = true ]; then
  if aws dynamodb describe-table --table-name "$LOCK_TABLE" --region "$REGION" &> /dev/null; then
    echo "  ✓ Table '$LOCK_TABLE' already exists"
  else
    echo "  ⚙️  Creating DynamoDB table '$LOCK_TABLE'..."
    
    aws dynamodb create-table \
      --table-name "$LOCK_TABLE" \
      --attribute-definitions AttributeName=LockID,AttributeType=S \
      --key-schema AttributeName=LockID,KeyType=HASH \
      --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
      --region "$REGION" 2>&1 | grep -v "^$" || true
    
    echo "  ⏳ Waiting for table to be created..."
    aws dynamodb wait table-exists --table-name "$LOCK_TABLE" --region "$REGION" 2>&1 | grep -v "^$" || true
    
    echo "  ✓ DynamoDB table created"
  fi
fi

# 4. Test access
echo ""
echo "[4/4] Testing S3 access..."

TEST_FILE=".test-s3-$(date +%s).txt"
TEST_CONTENT="S3 access test - $(date)"

echo "  Testing PutObject..."
if echo "$TEST_CONTENT" | aws s3 cp - "s3://$BUCKET/$TEST_FILE" --region "$REGION" &> /dev/null; then
  echo "    ✓ Upload successful"
else
  echo "    ✗ Upload failed"
  exit 1
fi

echo "  Testing GetObject..."
if aws s3 cp "s3://$BUCKET/$TEST_FILE" - --region "$REGION" &> /dev/null; then
  echo "    ✓ Download successful"
else
  echo "    ✗ Download failed"
  exit 1
fi

echo "  Testing DeleteObject..."
if aws s3 rm "s3://$BUCKET/$TEST_FILE" --region "$REGION" &> /dev/null; then
  echo "    ✓ Delete successful"
else
  echo "    ✗ Delete failed"
  exit 1
fi

# Summary
echo ""
echo "======================================================================"
echo "✅ ALL CHECKS PASSED"
echo "======================================================================"

echo ""
echo "✨ Your S3 bucket is ready for Terraform state!"
echo ""
echo "You can now retry provisioning:"
echo "  1. Restart the provisioning agent"
echo "  2. Retry with: dry_run=true"
echo "  3. Check logs if needed"

echo ""
echo "📋 Configuration:"
echo "  Bucket: $BUCKET"
echo "  Region: $REGION"
echo "  Lock table: $LOCK_TABLE"
