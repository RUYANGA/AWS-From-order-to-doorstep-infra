#!/usr/bin/env bash
# Put one malformed and one good-looking-but-invalid message on the delivery
# intake queue, then show they were set aside in the DLQ with the reason,
# while real orders keep flowing.
#   scripts/send-poison.sh test
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
Q="$(queue_url delivery-intake)"
aws sqs send-message --queue-url "$Q" --message-body 'this is not json' >/dev/null
aws sqs send-message --queue-url "$Q" --message-body '{"detail-type":"OrderPlaced","detail":{"orderId":"x"}}' >/dev/null
echo "Sent 2 bad messages. Place a normal order now; it will still reach riders."
sleep 15
echo "Dead-letter queue contents (reason in rejectReason):"
aws sqs receive-message --queue-url "$(queue_url delivery-intake-dlq)" --max-number-of-messages 10 \
  --visibility-timeout 0 --message-attribute-names All \
  --query "Messages[].{body:Body,reason:MessageAttributes.rejectReason.StringValue,from:MessageAttributes.sourceQueue.StringValue}" \
  --output table
