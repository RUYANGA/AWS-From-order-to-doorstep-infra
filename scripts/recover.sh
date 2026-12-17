#!/usr/bin/env bash
# Repair a part and replay everything it missed.
#   scripts/recover.sh test rider-alerts
# 1. Removes the throttle so the part runs again; its queue drains by itself.
# 2. Redrives anything that reached its dead-letter queue during the outage
#    back into the work queue. Handlers are idempotent, so nothing is emailed twice.
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
PART="${2:?part required}"

for f in $(part_functions "$PART"); do
  aws lambda delete-function-concurrency --function-name "$(fn "$f")"
  echo "REPAIRED: $(fn "$f")"
done

for q in $(part_queues "$PART"); do
  dlq_url="$(queue_url "$q-dlq")"
  waiting=$(aws sqs get-queue-attributes --queue-url "$dlq_url" --attribute-names ApproximateNumberOfMessages \
    --query Attributes.ApproximateNumberOfMessages --output text)
  echo "$q: $waiting message(s) in DLQ"
  if [ "$waiting" != "0" ]; then
    aws sqs start-message-move-task --source-arn "$(queue_arn "$q-dlq")" --destination-arn "$(queue_arn "$q")" >/dev/null
    echo "  redriving them to $q"
  fi
done
echo "Done. Watch the queue drain:  aws sqs get-queue-attributes --queue-url \$(aws sqs get-queue-url --queue-name ${PROJECT}-${ENVIRONMENT}-<queue> --query QueueUrl --output text) --attribute-names All"
