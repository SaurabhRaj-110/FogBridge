#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export AWS_DEFAULT_REGION=ap-south-1 AWS_REGION=ap-south-1 AWS_PAGER=''
stack=fogbridge-winter-2026
python3 infra/pack.py
aws cloudformation validate-template --template-body file://FogBridge.yaml >/dev/null
aws cloudformation deploy --stack-name "$stack" --template-file FogBridge.yaml --capabilities CAPABILITY_IAM --no-fail-on-empty-changeset
output() { aws cloudformation describe-stacks --stack-name "$stack" --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
url=$(output Url)
echo "Demo URL $url"
echo "Show real executions with: aws logs tail $(output LogGroup) --region ap-south-1 --since 10m"
for attempt in 1 2 3; do
  if python3 infra/smoke.py "$url"; then exit 0; fi
  sleep 5
done
echo "Stack created but smoke test failed. Inspect CloudWatch logs." >&2
exit 1
