#!/usr/bin/env bash
# One-screen health view: every work queue and DLQ depth, and which functions are throttled.
#   scripts/status.sh test
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
printf "%-36s %8s %10s\n" QUEUE WAITING IN-FLIGHT
for q in rider-alerts customer-alerts delivery-intake photo-uploaded order-status; do
  for name in "$q" "$q-dlq"; do
    read -r a b < <(aws sqs get-queue-attributes --queue-url "$(queue_url "$name")" \
      --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible \
      --query "Attributes.[ApproximateNumberOfMessages,ApproximateNumberOfMessagesNotVisible]" --output text)
    printf "%-36s %8s %10s\n" "${PROJECT}-${ENVIRONMENT}-$name" "$a" "$b"
  done
done
for name in event-delivery-dlq stream-failures-dlq; do
  n=$(aws sqs get-queue-attributes --queue-url "$(queue_url "$name")" --attribute-names ApproximateNumberOfMessages \
    --query Attributes.ApproximateNumberOfMessages --output text)
  printf "%-36s %8s\n" "${PROJECT}-${ENVIRONMENT}-$name" "$n"
done
echo
echo "Throttled (broken) functions:"
for f in orders-api orders-outbox-relay orders-status-updater deliveries-api deliveries-intake deliveries-completion deliveries-outbox-relay rider-alerts customer-alerts identity-post-confirmation; do
  c=$(aws lambda get-function-concurrency --function-name "$(fn "$f")" --query ReservedConcurrentExecutions --output text 2>/dev/null || true)
  [ "$c" = "0" ] && echo "  $(fn "$f")"
done
true
