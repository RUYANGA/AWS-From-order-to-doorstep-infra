#!/usr/bin/env bash
# Store the GitHub token Amplify needs, in Secrets Manager in the target Region.
# The token is read silently and piped via stdin: it never appears in the
# repository, shell history, process list or any plain-text file.
#   scripts/store-github-token.sh test
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
NAME="${SECRET_NAME:-onward/github-token}"
read -r -s -p "GitHub fine-grained token (on the APP repository: Contents read-only, Webhooks read/write): " TOKEN; echo
SECRET_JSON=$(TOKEN="$TOKEN" python3 -c 'import json,os; print(json.dumps({"token": os.environ["TOKEN"]}))')
unset TOKEN
if aws secretsmanager describe-secret --secret-id "$NAME" >/dev/null 2>&1; then
  printf '%s' "$SECRET_JSON" | aws secretsmanager put-secret-value --secret-id "$NAME" --secret-string file:///dev/stdin >/dev/null
else
  printf '%s' "$SECRET_JSON" | aws secretsmanager create-secret --name "$NAME" \
    --description "GitHub token for Amplify Hosting (${PROJECT}-${ENVIRONMENT})" \
    --tags Key=Project,Value="$PROJECT" Key=Environment,Value="$ENVIRONMENT" \
    --secret-string file:///dev/stdin >/dev/null
fi
unset SECRET_JSON
echo "Stored secret '$NAME' in $REGION."
