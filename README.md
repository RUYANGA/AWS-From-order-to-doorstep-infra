# From Order to Doorstep Without Dropping a Parcel — infra

- Discovery report: https://claude.ai/artifact/7w1aaFMAARz4ZYDGidMzp7
- Architecture diagram: https://claude.ai/artifact/XuMA9kDRK6nnjh6dtwNQtt (text version in `docs/architecture.md`)

A serverless, event-driven ordering and delivery system on AWS, defined in one
AWS SAM template (`templates/template.yaml` in this repository) and deployable unchanged to two
environments: **test** (eu-west-1, Ireland) and **prod** (eu-central-1,
Frankfurt). Backend in Python 3.12 on AWS Lambda (Arm). Frontend: one static
web app for customers and riders, hosted by AWS Amplify.

The system lives in **two repositories**, cloned side by side:

| Repository | Holds |
|---|---|
| **from-order-to-doorstep-app** | Lambda code (`src/`), web frontend (`frontend/`, `amplify.yml`), unit tests |
| **from-order-to-doorstep-infra** (this one) | the one SAM template, `samconfig.toml`, ops scripts, pipeline, docs |

```
workspace/
├── from-order-to-doorstep-app/      # app repository
└── from-order-to-doorstep-infra/    # this repository
    ├── templates/
    │   └── template.yaml            # the whole system, one SAM template
    │                                #   CodeUri -> ../../from-order-to-doorstep-app/src/...
    ├── samconfig.toml               # test + prod environments (Region, stack, tags)
    ├── config/                      # example.env (real <env>.env files are git-ignored)
    ├── scripts/                     # deploy, break/recover, status, security checks, poison test
    ├── docs/                        # architecture diagram source, cost model
    └── .github/
        ├── workflows/pipeline.yaml  # two-stage SAM pipeline (OIDC, no keys)
        └── actions/                 # validate, build, package, deploy steps
```

The template builds the function code from the app repository, so **clone both
next to each other** before running `sam build` or `scripts/deploy.sh`. The
pipeline does the same: it checks out this repository and the app repository
(`vars.APP_REPOSITORY`) side by side in the runner.

## How it works

| Part | What it does | Owns | Hears about | Announces |
|---|---|---|---|---|
| Identity (Cognito + PostConfirmation) | Customers sign up; riders are seeded by the stack | User pool, groups | – | `CustomerRegistered` |
| Orders | `POST/GET /orders` (customers only); marks orders delivered | `orders` table | `OrderDelivered` | `OrderPlaced`, `OrderCompleted` (via table stream) |
| Deliveries | `GET /deliveries`, photo upload form (riders only); completes on photo upload | `deliveries` table, photo bucket | `OrderPlaced`, S3 `Object Created` | `OrderDelivered` (via table stream) |
| Rider alerts | Emails every rider once per new order | ledger table, rider SNS topic | `OrderPlaced` | – |
| Customer alerts | Subscribes customers; emails one customer once on delivery | ledger table, customer SNS topic | `CustomerRegistered`, `OrderCompleted` | – |

* **No part calls another.** Each writes only its own DynamoDB table. A small
  *outbox relay* reads the table's stream and puts the change on the
  EventBridge bus. Rules route each event to the SQS queue of every part that
  cares.
* **Every consumer has its own queue and dead-letter queue** (14-day retention,
  10 attempts, partial-batch failure). A broken consumer just stops draining
  its own queue. When it is repaired the queue drains; anything that reached
  the DLQ is redriven (`scripts/recover.sh`).
* **No duplicate emails.** Every handler is idempotent: conditional writes for
  state changes, and a DynamoDB ledger keyed by business id (e.g.
  `rider-alert#<orderId>`) in front of every email.
* **Malformed messages** are copied to the DLQ with a `rejectReason`
  attribute and do not block the rest of the batch.
* **Roles are enforced by the backend.** API Gateway verifies the Cognito JWT;
  each Lambda checks the `cognito:groups` claim and refuses anyone not in
  exactly the right group (403). Only administrators (the stack) can put
  someone in `riders`; sign-up only ever adds `customers`.
* **Photos** go browser → private S3 bucket through a 5-minute pre-signed POST
  restricted to one key, an image type and 10 MB. Block Public Access is on,
  TLS is required, and no route in the API accepts a file.
* **Stretch objective (no silent loss between "saved" and "announced")** is
  closed with the transactional-outbox pattern using DynamoDB Streams as the
  outbox: the order is saved in one write, and the stream guarantees the
  relay sees it, retrying until it is announced (see the discovery report).

## Deploy (one environment)

Prerequisites: AWS CLI v2, SAM CLI, Python 3.12, credentials for the account.

```bash
# 0. Both repositories, side by side
git clone <your-org>/from-order-to-doorstep-app
git clone <your-org>/from-order-to-doorstep-infra && cd from-order-to-doorstep-infra

# 1. GitHub token for Amplify, stored in Secrets Manager (read silently, never in git)
scripts/store-github-token.sh test

# 2. Your settings (git-ignored): rider emails, APP repository URL
cp config/example.env config/test.env && $EDITOR config/test.env

# 3. Build, deploy, start the web app build
scripts/deploy.sh test
```

After deploying: each rider gets (a) a Cognito email with a temporary password
and (b) an "AWS Notification – Subscription Confirmation" email; they click
the link once. Customers get the same subscription email after confirming
sign-up.

### The second environment, with no template edits

```bash
scripts/store-github-token.sh prod
cp config/example.env config/prod.env && $EDITOR config/prod.env
scripts/deploy.sh prod       # = sam deploy --config-env prod --config-file samconfig.toml -> onward-prod in eu-central-1
```

Everything that differs (stack name, Region, `Environment` parameter, tags) is
in `samconfig.toml`. All resource names include `${Environment}` and, where
global (the S3 bucket), the account and Region, so the two stacks never clash.

### Pipeline (SAM pipeline tooling)

```bash
sam pipeline bootstrap --stage test --region eu-west-1    --permissions-provider oidc \
  --oidc-provider github-actions --github-org <org> --github-repo from-order-to-doorstep-infra --deployment-branch main
sam pipeline bootstrap --stage prod --region eu-central-1 --permissions-provider oidc \
  --oidc-provider github-actions --github-org <org> --github-repo from-order-to-doorstep-infra --deployment-branch main
```

Put the printed role ARNs and bucket names into this repository's GitHub
**variables** (`TESTING_PIPELINE_EXECUTION_ROLE`, … see the top of
`.github/workflows/pipeline.yaml`), plus `TEST_RIDER1_EMAIL`, `TEST_RIDER2_EMAIL`,
`APP_REPOSITORY` (`<org>/from-order-to-doorstep-app`) and `APP_BRANCH`. If the
app repository is private, add a secret `APP_REPO_TOKEN` (fine-grained, app
repository only, Contents read-only).

The pipeline runs on a push to `main` here, on an `app-updated` event sent by
the app repository's CI after its tests pass, or by hand. It runs the app's
unit tests, validates, builds and deploys **test**. A manual run with
`deploy_prod=true` deploys **prod** from the same packaged template behind an
approval.

## Live review runbook

| Client check | How to show it |
|---|---|
| Customer signs up, confirms, signs in to orders page | Web app → *Create customer account* → code from email → lands on *Place an order* |
| Seeded riders sign in to rider screens; no rider sign-up | Rider signs in with emailed temporary password → *Open deliveries*. Sign-up only ever adds `customers` (see `src/identity/post_confirmation/app.py` in the app repository; `RidersGroup` only referenced by stack-created users) |
| Wrong role refused by the backend | `scripts/security-checks.sh test` (401/403 table) |
| Order → every rider emailed + order in riders' list | Place order; show both rider inboxes and rider screen |
| Photo → only that customer emailed, order shows delivered | Rider completes with photo; customer screen shows *Delivered*; SNS filter policy `{"customerId":[...]}` on each customer subscription |
| Riders cannot see customer details | `scripts/security-checks.sh` prints the rider payload fields: `orderId, items, address, placedAt` |
| Any one part broken, others keep working | `scripts/break.sh test <part>` (orders, rider-alerts, deliveries, customer-alerts, order-status, orders-relay) → `scripts/status.sh test` shows the backlog |
| Repaired part catches up, no duplicates | `scripts/recover.sh test <part>` → backlog drains; ledger table shows one `COMPLETED` row per email |
| Malformed message doesn't block good ones | `scripts/send-poison.sh test` → DLQ table with `rejectReason` |
| Direct photo request refused; photo bypassed backend | `scripts/security-checks.sh` anonymous GET → 403; deliveries API log only shows "photo upload form issued" |
| No credentials in repo | `gitleaks detect` (also runs in the pipeline); rider seeding uses emails only |
| Second environment / rebuild from repo | `scripts/deploy.sh prod`, or `sam deploy --config-env prod --config-file "$PWD/samconfig.toml"` |

## Cost (Finance Lead)

`python3 docs/cost_model.py` — about **$0.20 per 1,000 orders** and about
**$2 a month with nobody using it**, none of it compute (SQS long-polling,
the Secrets Manager secret, and 9 alarms). Details and the comparison with a
server-based design are in the discovery report.

## Tests

```bash
(cd ../from-order-to-doorstep-app && python3 -m pytest -q tests)   # roles, poison handling, idempotency, event contents
sam validate --lint --template-file templates/template.yaml
```

## Company standards

Naming: `${ProjectName}-${Environment}-<component>` on every named resource.
Tags: applied to the whole stack from `samconfig.toml`. **The tag keys and
values are placeholders until they are checked against the Onward Client
Profile.**
