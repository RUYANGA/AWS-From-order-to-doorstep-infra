#!/usr/bin/env bash
# Shared helpers for the ops scripts. Usage: source scripts/lib.sh <test|prod>
set -euo pipefail

ENVIRONMENT="${1:-${ONWARD_ENV:-test}}"
case "$ENVIRONMENT" in
  test) REGION="${REGION:-eu-west-1}" ;;
  prod) REGION="${REGION:-eu-central-1}" ;;
  *) echo "Environment must be test or prod" >&2; exit 1 ;;
esac
PROJECT="${PROJECT:-onward}"
STACK="${PROJECT}-${ENVIRONMENT}"
export AWS_REGION="$REGION" AWS_DEFAULT_REGION="$REGION"

output() {  # output <OutputKey>
  aws cloudformation describe-stacks --stack-name "$STACK" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}
fn() { echo "${PROJECT}-${ENVIRONMENT}-$1"; }
queue_url() { aws sqs get-queue-url --queue-name "${PROJECT}-${ENVIRONMENT}-$1" --query QueueUrl --output text; }
queue_arn() { aws sqs get-queue-attributes --queue-url "$(queue_url "$1")" --attribute-names QueueArn --query Attributes.QueueArn --output text; }

# Which functions and queues make up each "part" the CTO named.
part_functions() {
  case "$1" in
    orders)          echo "orders-api" ;;
    orders-relay)    echo "orders-outbox-relay" ;;
    rider-alerts)    echo "rider-alerts" ;;
    deliveries)      echo "deliveries-api deliveries-intake deliveries-completion" ;;
    customer-alerts) echo "customer-alerts" ;;
    order-status)    echo "orders-status-updater" ;;
    *) echo "Unknown part '$1'. Use: orders | orders-relay | rider-alerts | deliveries | customer-alerts | order-status" >&2; return 1 ;;
  esac
}
part_queues() {
  case "$1" in
    rider-alerts)    echo "rider-alerts" ;;
    deliveries)      echo "delivery-intake photo-uploaded" ;;
    customer-alerts) echo "customer-alerts" ;;
    order-status)    echo "order-status" ;;
    *)               echo "" ;;
  esac
}
