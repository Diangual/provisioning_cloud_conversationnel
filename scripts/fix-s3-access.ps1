#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Auto-fix S3 access issues for provisioning agent
    
.DESCRIPTION
    Automatically creates S3 bucket, sets permissions, and validates access
    
.PARAMETER CreateBucket
    Create the S3 bucket if it doesn't exist
    
.PARAMETER CreateDynamoDB
    Create the DynamoDB locks table
    
.EXAMPLE
    .\scripts\fix-s3-access.ps1 -CreateBucket -CreateDynamoDB
#>

param(
  [switch]$CreateBucket,
  [switch]$CreateDynamoDB,
  [string]$Bucket = "prov-agent-tfstate-894759051516",
  [string]$Region = "eu-west-1",
  [string]$LockTable = "terraform-locks"
)

$ErrorActionPreference = "Stop"

Write-Host "=" * 70
Write-Host "S3 Access Fix" -ForegroundColor Cyan
Write-Host "=" * 70

# 1. Verify AWS CLI
Write-Host "`n[1/4] Verifying AWS CLI..." -ForegroundColor Yellow
try {
  aws sts get-caller-identity --region $Region | Out-Null
  $identity = aws sts get-caller-identity --region $Region 2>&1 | ConvertFrom-Json
  Write-Host "  ✓ Connected as: $($identity.Arn)" -ForegroundColor Green
} catch {
  Write-Host "  ✗ AWS CLI error: $_" -ForegroundColor Red
  Write-Host "  💡 Set credentials:" -ForegroundColor Yellow
  Write-Host "      export AWS_ACCESS_KEY_ID=your-key" -ForegroundColor Yellow
  Write-Host "      export AWS_SECRET_ACCESS_KEY=your-secret" -ForegroundColor Yellow
  exit 1
}

# 2. Create S3 bucket if requested
Write-Host "`n[2/4] Checking S3 bucket..." -ForegroundColor Yellow
$bucket_exists = $false
try {
  aws s3 ls "s3://$Bucket" --region $Region 2>&1 | Out-Null
  Write-Host "  ✓ Bucket '$Bucket' already exists" -ForegroundColor Green
  $bucket_exists = $true
} catch {
  if ($_ -match "NoSuchBucket|404") {
    if ($CreateBucket) {
      Write-Host "  ⚙️  Creating bucket '$Bucket' in $Region..." -ForegroundColor Yellow
      try {
        aws s3api create-bucket `
          --bucket $Bucket `
          --region $Region `
          --create-bucket-configuration LocationConstraint=$Region 2>&1 | Out-Null
        
        # Wait for bucket to be created
        Start-Sleep -Seconds 2
        
        # Enable versioning
        aws s3api put-bucket-versioning `
          --bucket $Bucket `
          --versioning-configuration Status=Enabled 2>&1 | Out-Null
        
        # Enable encryption
        aws s3api put-bucket-encryption `
          --bucket $Bucket `
          --server-side-encryption-configuration '{
            "Rules": [{
              "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
              }
            }]
          }' 2>&1 | Out-Null
        
        # Block public access
        aws s3api put-public-access-block `
          --bucket $Bucket `
          --public-access-block-configuration `
          "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true" 2>&1 | Out-Null
        
        Write-Host "  ✓ Bucket created with encryption and versioning enabled" -ForegroundColor Green
        $bucket_exists = $true
      } catch {
        Write-Host "  ✗ Failed to create bucket: $_" -ForegroundColor Red
        exit 1
      }
    } else {
      Write-Host "  ✗ Bucket '$Bucket' does not exist" -ForegroundColor Red
      Write-Host "  💡 Use: .\scripts\fix-s3-access.ps1 -CreateBucket" -ForegroundColor Yellow
      exit 1
    }
  } elseif ($_ -match "AccessDenied|403") {
    Write-Host "  ✗ Access denied to bucket '$Bucket'" -ForegroundColor Red
    Write-Host "  💡 Check IAM permissions - you need:" -ForegroundColor Yellow
    Write-Host "      - s3:GetObject" -ForegroundColor Yellow
    Write-Host "      - s3:PutObject" -ForegroundColor Yellow
    Write-Host "      - s3:DeleteObject" -ForegroundColor Yellow
    Write-Host "      - s3:ListBucket" -ForegroundColor Yellow
    Write-Host "      - s3:GetBucketVersioning" -ForegroundColor Yellow
    exit 1
  } else {
    Write-Host "  ✗ Error: $_" -ForegroundColor Red
    exit 1
  }
}

# 3. Create DynamoDB table if requested
Write-Host "`n[3/4] Checking DynamoDB locks table..." -ForegroundColor Yellow
if ($CreateDynamoDB) {
  try {
    aws dynamodb describe-table --table-name $LockTable --region $Region 2>&1 | Out-Null
    Write-Host "  ✓ Table '$LockTable' already exists" -ForegroundColor Green
  } catch {
    if ($_ -match "ResourceNotFoundException") {
      Write-Host "  ⚙️  Creating DynamoDB table '$LockTable'..." -ForegroundColor Yellow
      try {
        aws dynamodb create-table `
          --table-name $LockTable `
          --attribute-definitions AttributeName=LockID,AttributeType=S `
          --key-schema AttributeName=LockID,KeyType=HASH `
          --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 `
          --region $Region 2>&1 | Out-Null
        
        # Wait for table
        Write-Host "  ⏳ Waiting for table to be created..." -ForegroundColor Gray
        aws dynamodb wait table-exists --table-name $LockTable --region $Region 2>&1 | Out-Null
        
        Write-Host "  ✓ DynamoDB table created" -ForegroundColor Green
      } catch {
        Write-Host "  ✗ Failed to create table: $_" -ForegroundColor Red
        exit 1
      }
    }
  }
}

# 4. Test access
Write-Host "`n[4/4] Testing S3 access..." -ForegroundColor Yellow
try {
  $test_file = ".test-s3-$(Get-Random).txt"
  $test_content = "S3 access test - $(Get-Date)"
  
  # Test upload
  Write-Host "  Testing PutObject..." -ForegroundColor Gray
  $test_content | aws s3 cp - "s3://$Bucket/$test_file" --region $Region 2>&1 | Out-Null
  Write-Host "    ✓ Upload successful" -ForegroundColor Green
  
  # Test download
  Write-Host "  Testing GetObject..." -ForegroundColor Gray
  $downloaded = aws s3 cp "s3://$Bucket/$test_file" - --region $Region 2>&1
  Write-Host "    ✓ Download successful" -ForegroundColor Green
  
  # Test delete
  Write-Host "  Testing DeleteObject..." -ForegroundColor Gray
  aws s3 rm "s3://$Bucket/$test_file" --region $Region 2>&1 | Out-Null
  Write-Host "    ✓ Delete successful" -ForegroundColor Green
} catch {
  Write-Host "  ✗ Access test failed: $_" -ForegroundColor Red
  exit 1
}

# Summary
Write-Host "`n" + ("=" * 70)
Write-Host "✅ ALL CHECKS PASSED" -ForegroundColor Green
Write-Host "=" * 70

Write-Host "`n✨ Your S3 bucket is ready for Terraform state!" -ForegroundColor Green
Write-Host "`nYou can now retry provisioning:" -ForegroundColor Yellow
Write-Host "  1. Restart the provisioning agent" -ForegroundColor White
Write-Host "  2. Retry with: dry_run=true" -ForegroundColor White
Write-Host "  3. Check logs if needed" -ForegroundColor White

Write-Host "`n📋 Configuration:" -ForegroundColor Gray
Write-Host "  Bucket: $Bucket" -ForegroundColor Gray
Write-Host "  Region: $Region" -ForegroundColor Gray
Write-Host "  Lock table: $LockTable" -ForegroundColor Gray
