# One-command deploy for Windows PowerShell: backend (SAM) + frontend (S3 + CloudFront).
# Prereqs: AWS CLI configured (aws configure), AWS SAM CLI, Node 18+, Python 3.12.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# PowerShell does not stop on failing native commands (sam, aws, npm), so check every exit code.
function Invoke-Step([string]$Name, [scriptblock]$Cmd) {
  & $Cmd
  if ($LASTEXITCODE -ne 0) { throw "Step failed: $Name (exit code $LASTEXITCODE). Fix the error above and run deploy.ps1 again." }
}

$Stack  = if ($env:STACK) { $env:STACK } else { "resume-ai" }
$Region = if ($env:AWS_REGION) { $env:AWS_REGION } else { "ap-southeast-2" }  # the only region the org SCP allows for CloudFormation
# CloudFront needs a verified AWS account. Until AWS Support verifies it, deploy with $env:ENABLE_CLOUDFRONT="false".
$EnableCloudFront = if ($env:ENABLE_CLOUDFRONT -eq "false") { "false" } else { "true" }

Write-Host "==> Checking AWS credentials"
Invoke-Step "aws sts get-caller-identity" { aws sts get-caller-identity --output table }

# A stack left in ROLLBACK_COMPLETE (failed first deploy) cannot be updated; it must be deleted first.
# (Windows PowerShell 5.1 throws on native stderr when ErrorActionPreference is Stop, so relax it here.)
$ErrorActionPreference = "Continue"
$status = aws cloudformation describe-stacks --stack-name $Stack --region $Region --query "Stacks[0].StackStatus" --output text 2>$null
$found = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = "Stop"
if ($found -and $status -eq "ROLLBACK_COMPLETE") {
  Write-Host "==> Previous deploy of $Stack failed (ROLLBACK_COMPLETE). Deleting it before redeploying..."
  Invoke-Step "delete stack" { aws cloudformation delete-stack --stack-name $Stack --region $Region }
  Invoke-Step "wait for delete" { aws cloudformation wait stack-delete-complete --stack-name $Stack --region $Region }
}

if (-not (Test-Path .jwt-secret)) {
  python -c "import secrets; print(secrets.token_urlsafe(48))" | Out-File -Encoding ascii -NoNewline .jwt-secret
}
$Secret = (Get-Content .jwt-secret -Raw).Trim()
$GeminiApiKey = if ($env:GEMINI_API_KEY) { $env:GEMINI_API_KEY } else { "" }
$GeminiModel = if ($env:GEMINI_MODEL) { $env:GEMINI_MODEL } else { "gemini-2.0-flash" }

Write-Host "==> Building backend"
if ($env:USE_CONTAINER) { Invoke-Step "sam build" { sam build --use-container } } else { Invoke-Step "sam build" { sam build } }

Write-Host "==> Deploying stack $Stack to $Region"
# SAM rejects an empty "Key=" override, so only pass the Gemini key when one is set.
$Overrides = @("JwtSecret=$Secret", "GeminiModel=$GeminiModel", "EnableCloudFront=$EnableCloudFront")
if ($GeminiApiKey) { $Overrides += "GeminiApiKey=$GeminiApiKey" }
Invoke-Step "sam deploy" {
  sam deploy --stack-name $Stack --region $Region --capabilities CAPABILITY_IAM --resolve-s3 `
    --no-confirm-changeset --no-fail-on-empty-changeset --parameter-overrides $Overrides
}

function Get-Out($key) {
  $v = aws cloudformation describe-stacks --stack-name $Stack --region $Region `
    --query "Stacks[0].Outputs[?OutputKey=='$key'].OutputValue" --output text
  if ($LASTEXITCODE -ne 0 -or -not $v -or $v -eq "None") { throw "Stack output '$key' not found. Did the deploy succeed?" }
  return $v.Trim()
}
$ApiUrl = Get-Out ApiUrl

if ($EnableCloudFront -eq "false") {
  Write-Host "==> CloudFront disabled: preparing the frontend to run locally against the live API"
  "VITE_API_URL=$ApiUrl" | Out-File -Encoding ascii frontend/.env.local
  Push-Location frontend
  try { Invoke-Step "npm ci" { npm ci } } finally { Pop-Location }
  Write-Host "`nAPI:  $ApiUrl"
  Write-Host "Backend is live. Start the website with:"
  Write-Host "   cd frontend; npm run dev"
  Write-Host "then open http://localhost:5173"
  return
}

$Bucket = Get-Out FrontendBucket; $DistId = Get-Out DistributionId; $SiteUrl = Get-Out SiteUrl

Write-Host "==> Building and publishing frontend"
"VITE_API_URL=$ApiUrl" | Out-File -Encoding ascii frontend/.env.production
Push-Location frontend
try {
  Invoke-Step "npm ci" { npm ci }
  Invoke-Step "npm run build" { npm run build }
} finally { Pop-Location }
Invoke-Step "s3 sync" { aws s3 sync frontend/dist "s3://$Bucket" --delete --region $Region }
Invoke-Step "cloudfront invalidation" { aws cloudfront create-invalidation --distribution-id $DistId --paths "/*" | Out-Null }

Write-Host "`nSite: $SiteUrl"
Write-Host "API:  $ApiUrl"
Write-Host "(CloudFront can take a few minutes to serve the new build.)"