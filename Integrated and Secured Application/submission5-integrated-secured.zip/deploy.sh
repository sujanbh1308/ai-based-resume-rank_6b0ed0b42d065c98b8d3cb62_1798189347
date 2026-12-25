#!/usr/bin/env bash
# One-command deploy: backend (SAM) + frontend (S3 + CloudFront).
# Prereqs: AWS CLI configured (aws configure), AWS SAM CLI, Node 18+, Python 3.12.
set -euo pipefail
cd "$(dirname "$0")"

STACK="${STACK:-resume-ai}"
REGION="${AWS_REGION:-ap-south-1}"
GEMINI_API_KEY="${GEMINI_API_KEY:-}"
GEMINI_MODEL="${GEMINI_MODEL:-gemini-2.0-flash}"

echo "==> Checking AWS credentials"
aws sts get-caller-identity --output table

# A stack left in ROLLBACK_COMPLETE (failed first deploy) cannot be updated; delete it first.
STATUS=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].StackStatus" --output text 2>/dev/null || true)
if [ "$STATUS" = "ROLLBACK_COMPLETE" ]; then
  echo "==> Previous deploy failed (ROLLBACK_COMPLETE). Deleting $STACK before redeploying..."
  aws cloudformation delete-stack --stack-name "$STACK" --region "$REGION"
  aws cloudformation wait stack-delete-complete --stack-name "$STACK" --region "$REGION"
fi

# Stable JWT secret so sessions survive redeploys. Keep this file private (it is git-ignored).
[ -f .jwt-secret ] || python3 -c "import secrets; print(secrets.token_urlsafe(48))" > .jwt-secret

echo "==> Building backend"
sam build ${USE_CONTAINER:+--use-container}

echo "==> Deploying stack $STACK to $REGION"
sam deploy --stack-name "$STACK" --region "$REGION" --capabilities CAPABILITY_IAM --resolve-s3 \
  --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "JwtSecret=$(cat .jwt-secret)" "GeminiApiKey=$GEMINI_API_KEY" "GeminiModel=$GEMINI_MODEL"

out() {
  local v
  v=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text)
  if [ -z "$v" ] || [ "$v" = "None" ]; then echo "Stack output '$1' not found. Did the deploy succeed?" >&2; exit 1; fi
  echo "$v"
}
API_URL=$(out ApiUrl); SITE_BUCKET=$(out FrontendBucket); DIST_ID=$(out DistributionId); SITE_URL=$(out SiteUrl)

echo "==> Building and publishing frontend"
echo "VITE_API_URL=$API_URL" > frontend/.env.production
(cd frontend && npm ci && npm run build)
aws s3 sync frontend/dist "s3://$SITE_BUCKET" --delete --region "$REGION"
aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths "/*" > /dev/null

echo
echo "Site: $SITE_URL"
echo "API:  $API_URL"
