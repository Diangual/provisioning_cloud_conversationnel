<#
.SYNOPSIS
    Pre-deployment validation script for AWS n8n deployment
    
.DESCRIPTION
    Validates all configuration files, AWS credentials, and prerequisites
    before running Terraform apply
    
.EXAMPLE
    .\scripts\validate-aws-deployment.ps1
    .\scripts\validate-aws-deployment.ps1 -Environment prod
#>

param(
  [string]$Environment = "dev",
  [switch]$Verbose = $false
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$tfDir = Join-Path $root "environments" $Environment "aws"
$chatbotDir = Join-Path $root "chatbot"
$agentDir = Join-Path $root "provisioning-agent"

Write-Host "=" * 70
Write-Host "AWS Deployment Pre-flight Validation" -ForegroundColor Cyan
Write-Host "Environment: $Environment" -ForegroundColor Cyan
Write-Host "=" * 70

$validationsPassed = 0
$validationsFailed = 0

function Test-Requirement {
  param(
    [string]$Name,
    [scriptblock]$Test,
    [string]$FailureMessage,
    [switch]$Critical
  )
  
  Write-Host "`n[TEST] $Name..." -ForegroundColor Yellow
  
  try {
    $result = & $Test
    if ($result) {
      Write-Host "  ✓ PASS" -ForegroundColor Green
      $script:validationsPassed++
      return $true
    } else {
      Write-Host "  ✗ FAIL: $FailureMessage" -ForegroundColor Red
      $script:validationsFailed++
      if ($Critical) {
        throw "Critical validation failed: $FailureMessage"
      }
      return $false
    }
  } catch {
    Write-Host "  ✗ ERROR: $_" -ForegroundColor Red
    $script:validationsFailed++
    if ($Critical) {
      throw $_
    }
    return $false
  }
}

# ========== PREREQUISITES ==========
Write-Host "`n### PREREQUISITES ###" -ForegroundColor Blue

Test-Requirement -Name "AWS CLI installed" -Critical {
  (Get-Command aws -ErrorAction SilentlyContinue) -ne $null
} -FailureMessage "AWS CLI not found. Install from: https://aws.amazon.com/cli/"

Test-Requirement -Name "Terraform installed" -Critical {
  (Get-Command terraform -ErrorAction SilentlyContinue) -ne $null
} -FailureMessage "Terraform not found. Install from: https://www.terraform.io/downloads"

Test-Requirement -Name "AWS credentials configured" -Critical {
  $result = aws sts get-caller-identity 2>$null
  return ($LASTEXITCODE -eq 0)
} -FailureMessage "AWS credentials not configured. Run: aws configure"

# ========== AWS RESOURCES ==========
Write-Host "`n### AWS RESOURCES ###" -ForegroundColor Blue

Test-Requirement -Name "S3 bucket exists (terraform state)" {
  aws s3 ls s3://n8n-terraform-state 2>$null | Select-String "terraform" | Measure-Object | Select-Object -ExpandProperty Count
} -FailureMessage "S3 bucket 'n8n-terraform-state' not found. Create with: aws s3api create-bucket --bucket n8n-terraform-state --region us-east-1"

Test-Requirement -Name "DynamoDB table exists (terraform locks)" {
  $table = aws dynamodb describe-table --table-name terraform-locks 2>$null
  return ($LASTEXITCODE -eq 0)
} -FailureMessage "DynamoDB table 'terraform-locks' not found. See AWS_DEPLOYMENT_GUIDE.md for creation steps"

# For dev, just check if key exists
if ($Environment -eq "dev") {
  Test-Requirement -Name "EC2 key pair exists (n8n-dev-key)" {
    $keys = aws ec2 describe-key-pairs --region us-east-1 2>$null | Select-String "n8n-dev-key"
    return ($keys.Count -gt 0)
  } -FailureMessage "EC2 key pair 'n8n-dev-key' not found. Create with: aws ec2 create-key-pair --key-name n8n-dev-key --region us-east-1"
}

# For prod
if ($Environment -eq "prod") {
  Test-Requirement -Name "EC2 key pair exists (n8n-prod-key)" {
    $keys = aws ec2 describe-key-pairs --region us-east-1 2>$null | Select-String "n8n-prod-key"
    return ($keys.Count -gt 0)
  } -FailureMessage "EC2 key pair 'n8n-prod-key' not found. Create with: aws ec2 create-key-pair --key-name n8n-prod-key --region us-east-1"
}

# ========== TERRAFORM CONFIGURATION ==========
Write-Host "`n### TERRAFORM CONFIGURATION ###" -ForegroundColor Blue

Test-Requirement -Name "Terraform directory exists" {
  Test-Path $tfDir
} -FailureMessage "Terraform directory not found: $tfDir"

Test-Requirement -Name "terraform.tfvars exists" {
  Test-Path (Join-Path $tfDir "terraform.tfvars")
} -FailureMessage "terraform.tfvars not found in $tfDir"

# Check tfvars for critical values
$tfvars = Get-Content (Join-Path $tfDir "terraform.tfvars") -Raw

Test-Requirement -Name "tfvars: key_name is not a placeholder" {
  -not ($tfvars -match 'key_name\s*=\s*"(your-|CHANGE|placeholder|example)')
} -FailureMessage "Update key_name in terraform.tfvars to an actual AWS key pair"

if ($Environment -eq "prod") {
  Test-Requirement -Name "tfvars: domain_name is set (prod)" {
    -not ($tfvars -match 'domain_name\s*=\s*"(yourdomain|example|CHANGE)')
  } -FailureMessage "Update domain_name in terraform.tfvars to your actual domain"

  Test-Requirement -Name "tfvars: allowed_ips is not 0.0.0.0/0 (prod)" {
    -not ($tfvars -match 'allowed_ips.*0\.0\.0\.0/0')
  } -FailureMessage "Update allowed_ips in terraform.tfvars to restrict access"

  Test-Requirement -Name "tfvars: db_password is not CHANGE_ME (prod)" {
    -not ($tfvars -match 'db_password.*CHANGE_ME')
  } -FailureMessage "Change db_password or use: terraform apply -var 'db_password=<secure-password>'"
}

# ========== APPLICATION CONFIGURATION ==========
Write-Host "`n### APPLICATION CONFIGURATION ###" -ForegroundColor Blue

Test-Requirement -Name ".env files exist (agent & chatbot)" {
  (Test-Path (Join-Path $agentDir ".env")) -and (Test-Path (Join-Path $chatbotDir ".env"))
} -FailureMessage "Copy .env.example to .env in provisioning-agent/ and chatbot/"

# Check agent .env
$agentEnv = Get-Content (Join-Path $agentDir ".env") -Raw -ErrorAction SilentlyContinue

Test-Requirement -Name "Agent .env: TF_STATE_BUCKET is set" {
  $agentEnv -and ($agentEnv -match 'AGENT_TF_STATE_BUCKET=.*[^=\s]')
} -FailureMessage "Set AGENT_TF_STATE_BUCKET in provisioning-agent/.env"

# Check chatbot .env
$chatbotEnv = Get-Content (Join-Path $chatbotDir ".env") -Raw -ErrorAction SilentlyContinue

Test-Requirement -Name "Chatbot .env: API key is set" {
  $chatbotEnv -and (($chatbotEnv -match 'MISTRAL_API_KEY=.*[^=\s]') -or ($chatbotEnv -match 'ANTHROPIC_API_KEY=.*[^=\s]'))
} -FailureMessage "Set MISTRAL_API_KEY or ANTHROPIC_API_KEY in chatbot/.env"

if ($Environment -eq "prod") {
  Test-Requirement -Name "Chatbot .env: dispatch_url is set (prod)" {
    $chatbotEnv -and ($chatbotEnv -match 'CHATBOT_DISPATCH_URL=https?://')
  } -FailureMessage "Set CHATBOT_DISPATCH_URL in chatbot/.env to your n8n production URL"
}

# ========== TERRAFORM VALIDATION ==========
Write-Host "`n### TERRAFORM VALIDATION ###" -ForegroundColor Blue

Push-Location $tfDir

Test-Requirement -Name "terraform init (initialize backend)" {
  terraform init -upgrade 2>&1 | Out-Null
  return ($LASTEXITCODE -eq 0)
} -FailureMessage "terraform init failed. Check credentials and S3 bucket access"

Test-Requirement -Name "terraform validate" {
  terraform validate 2>&1 | Out-Null
  return ($LASTEXITCODE -eq 0)
} -FailureMessage "terraform validate failed. Check syntax in main.tf, variables.tf"

Test-Requirement -Name "terraform plan (dry-run)" {
  if ($Environment -eq "prod") {
    terraform plan -var="db_password=test-password" 2>&1 | Out-Null
  } else {
    terraform plan 2>&1 | Out-Null
  }
  return ($LASTEXITCODE -eq 0)
} -FailureMessage "terraform plan failed. Review errors above"

Pop-Location

# ========== SUMMARY ==========
Write-Host "`n" + ("=" * 70)
Write-Host "VALIDATION SUMMARY" -ForegroundColor Cyan
Write-Host ("=" * 70)

$total = $validationsPassed + $validationsFailed
$percentage = if ($total -gt 0) { [int]($validationsPassed / $total * 100) } else { 0 }

Write-Host "✓ Passed: $validationsPassed"
Write-Host "✗ Failed: $validationsFailed"
Write-Host "━━━━━━━━━━━━━━━━━━"
Write-Host "Total: $total tests ($percentage% passing)"

if ($validationsFailed -eq 0) {
  Write-Host "`n✓ ALL VALIDATIONS PASSED - Ready to deploy!" -ForegroundColor Green
  Write-Host "`nNext steps:" -ForegroundColor Yellow
  Write-Host "  cd environments/$Environment/aws"
  if ($Environment -eq "prod") {
    Write-Host "  terraform apply -var 'db_password=<your-secure-password>'"
  } else {
    Write-Host "  terraform apply"
  }
  exit 0
} else {
  Write-Host "`n✗ VALIDATION FAILED - Fix errors above before deploying" -ForegroundColor Red
  exit 1
}
