#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Diagnostics for AWS S3 access issues with Terraform state bucket
    
.DESCRIPTION
    Checks IAM permissions, S3 bucket access, and Terraform configuration
    
.EXAMPLE
    .\scripts\diagnose-s3-access.ps1
#>

param(
  [string]$Bucket = "prov-agent-tfstate-894759051516",
  [string]$Region = "eu-west-1"
)

$ErrorActionPreference = "Stop"

Write-Host "=" * 70
Write-Host "AWS S3 Access Diagnostics" -ForegroundColor Cyan
Write-Host "=" * 70

# 1. Check AWS CLI
Write-Host "`n[1/6] Checking AWS CLI..." -ForegroundColor Yellow
try {
  $version = aws --version 2>&1
  Write-Host "  ✓ AWS CLI: $version" -ForegroundColor Green
} catch {
  Write-Host "  ✗ AWS CLI not found or error: $_" -ForegroundColor Red
  exit 1
}

# 2. Check current credentials
Write-Host "`n[2/6] Checking AWS credentials..." -ForegroundColor Yellow
try {
  $identity = aws sts get-caller-identity --region $Region 2>&1 | ConvertFrom-Json
  Write-Host "  ✓ AWS Account: $($identity.Account)" -ForegroundColor Green
  Write-Host "  ✓ AWS User/Role: $($identity.Arn)" -ForegroundColor Green
} catch {
  Write-Host "  ✗ Cannot access AWS STS: $_" -ForegroundColor Red
  Write-Host "  ⚠️  Make sure to set AWS credentials via environment:" -ForegroundColor Yellow
  Write-Host "      export AWS_ACCESS_KEY_ID=your-key" -ForegroundColor Yellow
  Write-Host "      export AWS_SECRET_ACCESS_KEY=your-secret" -ForegroundColor Yellow
  exit 1
}

# 3. Check bucket existence
Write-Host "`n[3/6] Checking S3 bucket existence..." -ForegroundColor Yellow
try {
  $bucket_exists = aws s3 ls "s3://$Bucket" --region $Region 2>&1
  Write-Host "  ✓ Bucket '$Bucket' exists and is accessible" -ForegroundColor Green
  Write-Host "  Contents (first 10 objects):" -ForegroundColor Gray
  aws s3 ls "s3://$Bucket" --region $Region --recursive 2>&1 | Select-Object -First 10 | ForEach-Object {
    Write-Host "    $_" -ForegroundColor Gray
  }
} catch {
  if ($_ -match "NoSuchBucket") {
    Write-Host "  ✗ Bucket '$Bucket' does not exist" -ForegroundColor Red
    Write-Host "  💡 Create it with:" -ForegroundColor Yellow
    Write-Host "      aws s3api create-bucket --bucket $Bucket --region $Region --create-bucket-configuration LocationConstraint=$Region" -ForegroundColor Yellow
  } elseif ($_ -match "AccessDenied|403") {
    Write-Host "  ✗ Access Denied (403) to bucket '$Bucket'" -ForegroundColor Red
    Write-Host "  💡 Check IAM permissions - user needs s3:GetObject, s3:PutObject, s3:ListBucket" -ForegroundColor Yellow
  } else {
    Write-Host "  ✗ Error accessing bucket: $_" -ForegroundColor Red
  }
}

# 4. Check IAM permissions
Write-Host "`n[4/6] Checking IAM S3 permissions..." -ForegroundColor Yellow
try {
  $policies = aws iam list-attached-user-policies --user-name $(aws sts get-caller-identity --query User --output text 2>$null) 2>&1
  if ($policies) {
    Write-Host "  ℹ️  Attached policies:" -ForegroundColor Gray
    $policies | ConvertFrom-Json | Select-Object -ExpandProperty AttachedPolicies | ForEach-Object {
      Write-Host "    - $($_.PolicyName)" -ForegroundColor Gray
    }
  }
} catch {
  Write-Host "  ℹ️  Could not list attached policies (may be a role, not user)" -ForegroundColor Gray
}

# 5. Test S3 operations
Write-Host "`n[5/6] Testing S3 operations..." -ForegroundColor Yellow

# Test GetObject
Write-Host "  Testing s3:GetObject..." -ForegroundColor Gray
try {
  $test_file = ".test-s3-access-$(Get-Random).txt"
  "test content" | aws s3 cp - "s3://$Bucket/$test_file" --region $Region 2>&1 | Out-Null
  Write-Host "    ✓ s3:PutObject works" -ForegroundColor Green
  
  aws s3 cp "s3://$Bucket/$test_file" - --region $Region 2>&1 | Out-Null
  Write-Host "    ✓ s3:GetObject works" -ForegroundColor Green
  
  aws s3 rm "s3://$Bucket/$test_file" --region $Region 2>&1 | Out-Null
  Write-Host "    ✓ s3:DeleteObject works" -ForegroundColor Green
} catch {
  Write-Host "    ✗ S3 operation failed: $_" -ForegroundColor Red
}

# 6. Check Terraform state files
Write-Host "`n[6/6] Checking Terraform state files..." -ForegroundColor Yellow
try {
  $states = aws s3 ls "s3://$Bucket/provisioned/" --region $Region --recursive 2>&1
  if ($states) {
    Write-Host "  ✓ Found terraform.tfstate files:" -ForegroundColor Green
    $states | ForEach-Object {
      Write-Host "    $_" -ForegroundColor Gray
    }
  } else {
    Write-Host "  ℹ️  No Terraform state files yet (will be created on first provisioning)" -ForegroundColor Gray
  }
} catch {
  if ($_ -match "NoSuchKey") {
    Write-Host "  ℹ️  No provisioned/ prefix yet (normal if first-time)" -ForegroundColor Gray
  } else {
    Write-Host "  ✗ Error listing state files: $_" -ForegroundColor Red
  }
}

# Summary
Write-Host "`n" + ("=" * 70)
Write-Host "DIAGNOSTICS COMPLETE" -ForegroundColor Cyan
Write-Host "=" * 70

Write-Host "`n📋 Next steps:" -ForegroundColor Yellow
Write-Host "  1. If bucket doesn't exist: Create it with the command above" -ForegroundColor White
Write-Host "  2. If access denied: Update IAM policy to allow S3 access" -ForegroundColor White
Write-Host "  3. If credentials missing: Set AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY" -ForegroundColor White
Write-Host "  4. Then retry provisioning with 'dry_run=true' first" -ForegroundColor White

Write-Host "`n💡 Required IAM permissions:" -ForegroundColor Yellow
Write-Host @"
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
        "arn:aws:s3:::$Bucket",
        "arn:aws:s3:::$Bucket/*"
      ]
    }
  ]
}
"@ -ForegroundColor Gray
