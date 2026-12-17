#!/usr/bin/env bash
# Print an ID token for a user (password read silently, never echoed or stored).
#   TOKEN=$(scripts/get-token.sh test rider@example.com)
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
EMAIL="${2:?email required}"
read -r -s -p "Password for $EMAIL: " PASSWORD; echo >&2
CLIENT="$(output UserPoolClientId)"
# Password goes to the CLI on stdin, so it never appears in the process list.
EMAIL="$EMAIL" PASSWORD="$PASSWORD" CLIENT="$CLIENT" python3 -c '
import json, os
print(json.dumps({"ClientId": os.environ["CLIENT"], "AuthFlow": "USER_PASSWORD_AUTH",
                  "AuthParameters": {"USERNAME": os.environ["EMAIL"], "PASSWORD": os.environ["PASSWORD"]}}))' |
  aws cognito-idp initiate-auth --cli-input-json file:///dev/stdin --query AuthenticationResult.IdToken --output text
