"""Cost model for the Finance Lead: idle cost per month and cost per 1,000 orders.

Run:  python3 docs/cost_model.py   (from the infra repository root)

Prices are AWS list prices (USD) checked in December 2026, mostly quoted for
us-east-1; eu-west-1 / eu-central-1 are typically 0-15% higher for some items
(for example DynamoDB). Free tiers are ignored in the per-order figure so the
number holds at any volume. Re-check in the AWS Pricing Calculator before
quoting externally.
"""

PRICE = {
    "http_api_per_m": 1.00,            # API Gateway HTTP API, per million requests
    "lambda_req_per_m": 0.20,          # Lambda requests
    "lambda_gb_s_arm": 0.0000133334,   # Lambda duration, Arm/Graviton
    "ddb_wru_per_m": 0.625,            # DynamoDB on-demand write request units
    "ddb_rru_per_m": 0.125,            # DynamoDB on-demand read request units
    "sqs_per_m": 0.40,                 # SQS standard requests
    "eb_custom_event_per_m": 1.00,     # EventBridge custom events (AWS service events are free)
    "sns_publish_per_m": 0.50,         # SNS publishes
    "sns_email_each": 2.00 / 100_000,  # SNS email deliveries
    "s3_put_per_k": 0.005,             # S3 PUT/POST
    "s3_gb_month": 0.023,              # S3 Standard storage
    "xray_trace_per_m": 5.00,          # X-Ray traces recorded (upper bound: every trace sampled)
    "logs_ingest_gb": 0.50,            # CloudWatch Logs ingestion
    "secret_month": 0.40,              # Secrets Manager secret (GitHub token for Amplify)
    "alarm_month": 0.10,               # CloudWatch standard alarm
}

# What one order costs, end to end: placed, riders alerted, delivered with a
# photo, order updated, customer told. Counts come from the code paths.
RIDERS = 2
PER_ORDER = {
    "api_requests": 1 + 3 + 5 + 1,          # place, customer checks x3, rider list x5, photo form
    "lambda_invocations": 4 + 2 + 1 + 1 + 6 + 1 + 2 + 1 + 1,  # = 19
    "lambda_avg_ms": 120,
    "lambda_mem_gb": 0.25,
    "ddb_wru": 2 + 2 + 2 + 3 + 4,           # order put/update, delivery put/update, 2 email ledgers (incl. GSIs)
    "ddb_rru": 3 + 10 + 1,                  # customer list, rider list, presign check
    "sqs_requests": 5 * 3,                  # 5 queue hops x (send, receive, delete)
    "eb_custom_events": 3,                  # OrderPlaced, OrderDelivered, OrderCompleted
    "sns_publishes": 2,                     # rider alert, customer alert
    "sns_emails": RIDERS + 1,
    "s3_puts": 1,
    "photo_mb": 2.0,
    "traces": 9,
    "log_kb": 15,
}


def per_order_cost(p=PRICE, o=PER_ORDER):
    lines = {
        "API Gateway (HTTP API)": o["api_requests"] * p["http_api_per_m"] / 1e6,
        "Lambda requests": o["lambda_invocations"] * p["lambda_req_per_m"] / 1e6,
        "Lambda duration (Arm)": o["lambda_invocations"] * (o["lambda_avg_ms"] / 1000) * o["lambda_mem_gb"] * p["lambda_gb_s_arm"],
        "DynamoDB writes": o["ddb_wru"] * p["ddb_wru_per_m"] / 1e6,
        "DynamoDB reads": o["ddb_rru"] * p["ddb_rru_per_m"] / 1e6,
        "SQS": o["sqs_requests"] * p["sqs_per_m"] / 1e6,
        "EventBridge": o["eb_custom_events"] * p["eb_custom_event_per_m"] / 1e6,
        "SNS publish": o["sns_publishes"] * p["sns_publish_per_m"] / 1e6,
        "SNS email delivery": o["sns_emails"] * p["sns_email_each"],
        "S3 upload": o["s3_puts"] * p["s3_put_per_k"] / 1000,
        "S3 storage (first month)": o["photo_mb"] / 1024 * p["s3_gb_month"],
        "X-Ray (upper bound)": o["traces"] * p["xray_trace_per_m"] / 1e6,
        "CloudWatch Logs": o["log_kb"] / (1024 * 1024) * p["logs_ingest_gb"],
    }
    return lines


def idle_month(p=PRICE):
    polled_queues = 5
    empty_receives = polled_queues * 450 * 730  # ~400-640 empty long-polls/hour/queue observed
    return {
        "Lambda, API Gateway, DynamoDB requests, EventBridge, SNS": 0.0,
        f"SQS empty long-polls ({empty_receives/1e6:.1f}M req, before the 1M free tier)": empty_receives * p["sqs_per_m"] / 1e6,
        "Secrets Manager (GitHub token for Amplify)": p["secret_month"],
        "CloudWatch alarms (9)": 9 * p["alarm_month"],
        "Storage (tables, logs, web app) at lab scale": 0.0,
        "Cognito (Lite, under 10,000 monthly users)": 0.0,
    }


if __name__ == "__main__":
    lines = per_order_cost()
    print("Cost per 1,000 orders (USD)")
    for k, v in sorted(lines.items(), key=lambda kv: -kv[1]):
        print(f"  {k:<28} {v * 1000:8.4f}")
    total = sum(lines.values()) * 1000
    print(f"  {'TOTAL':<28} {total:8.4f}   (~{total / 10:.2f} cents per order)")
    print()
    idle = idle_month()
    print("Cost per month with nobody using it (USD)")
    for k, v in idle.items():
        print(f"  {k:<72} {v:6.2f}")
    print(f"  {'TOTAL':<72} {sum(idle.values()):6.2f}   (compute: 0.00)")
