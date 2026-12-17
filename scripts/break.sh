#!/usr/bin/env bash
# Simulate a fault in one part: its functions are throttled to zero, so every
# call or message to them fails, exactly like a crashed component.
#   scripts/break.sh test rider-alerts
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
PART="${2:?part required}"
for f in $(part_functions "$PART"); do
  aws lambda put-function-concurrency --function-name "$(fn "$f")" --reserved-concurrent-executions 0 >/dev/null
  echo "BROKEN: $(fn "$f") (reserved concurrency 0)"
done
echo "Other parts keep working. Messages for '$PART' wait in its queue (and its DLQ after 10 tries)."
