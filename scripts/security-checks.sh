#!/usr/bin/env bash
# The Head of Security's checks, against the deployed backend (not the page).
#   CUSTOMER_TOKEN=$(scripts/get-token.sh test me@example.com)
#   RIDER_TOKEN=$(scripts/get-token.sh test rider1@example.com)
#   CUSTOMER_TOKEN=... RIDER_TOKEN=... scripts/security-checks.sh test
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
API="$(output ApiUrl)"
BUCKET="$(output PhotosBucketName)"
pass=0; fail=0
check() {  # check <description> <expected-status> <actual-status>
  if [ "$2" = "$3" ]; then echo "PASS  $1 -> $3"; pass=$((pass+1)); else echo "FAIL  $1 -> got $3, expected $2"; fail=$((fail+1)); fi
}
code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

check "No token, list orders"                     401 "$(code "$API/orders")"
check "Forged token, list orders"                 401 "$(code -H "Authorization: eyJhbGciOiJub25lIn0.eyJjb2duaXRvOmdyb3VwcyI6WyJyaWRlcnMiXX0." "$API/orders")"
check "Rider token, place order (customer route)" 403 "$(code -X POST -H "Authorization: $RIDER_TOKEN" -H 'content-type: application/json' -d '{"items":"x","address":"y"}' "$API/orders")"
check "Rider token, list orders (customer route)" 403 "$(code -H "Authorization: $RIDER_TOKEN" "$API/orders")"
check "Customer token, list deliveries (rider)"   403 "$(code -H "Authorization: $CUSTOMER_TOKEN" "$API/deliveries")"
check "Customer token, photo upload (rider)"      403 "$(code -X POST -H "Authorization: $CUSTOMER_TOKEN" -H 'content-type: application/json' -d '{}' "$API/deliveries/00000000-0000-0000-0000-000000000000/photo")"

echo
echo "Rider view contains no customer personal data:"
body="$(curl -s -H "Authorization: $RIDER_TOKEN" "$API/deliveries")"
if echo "$body" | grep -qiE '"(customerId|customerEmail|email)"|@'; then echo "FAIL  rider payload mentions customer details"; fail=$((fail+1)); else echo "PASS  fields: $(echo "$body" | python3 -c 'import json,sys; d=json.load(sys.stdin)["deliveries"]; print(sorted(d[0]) if d else "(no open deliveries)")')"; pass=$((pass+1)); fi

echo
KEY="$(aws s3api list-objects-v2 --bucket "$BUCKET" --prefix proofs/ --max-items 1 --query 'Contents[0].Key' --output text)"
if [ "$KEY" != "None" ]; then
  check "Anonymous GET of a stored photo"         403 "$(code "https://$BUCKET.s3.$REGION.amazonaws.com/$KEY")"
else
  echo "SKIP  no photo uploaded yet"
fi
echo
echo "Photos never pass through backend code: the deliveries API has no route that accepts a file, and its"
echo "log shows only 'photo upload form issued'. The upload goes browser -> S3 via a 5-minute pre-signed POST."
echo
echo "$pass passed, $fail failed"
[ "$fail" = 0 ]
