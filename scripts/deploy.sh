#!/usr/bin/env bash
# Build and deploy one environment from this repository, then build the web app.
# Run from anywhere; paths are relative to from-order-to-doorstep-infra/.
#   cp config/example.env config/test.env   # edit: rider emails, repo URL
#   scripts/deploy.sh test
# The same template deploys prod with:  scripts/deploy.sh prod
set -euo pipefail
source "$(dirname "$0")/lib.sh" "$1"
INFRA_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CONF="${INFRA_DIR}/config/${ENVIRONMENT}.env"
[ -f "$CONF" ] || { echo "Missing $CONF (copy config/example.env)"; exit 1; }
# shellcheck disable=SC1090
source "$CONF"

# The template is templates/template.yaml and the settings samconfig.toml; the
# function code it builds comes from the app repository, cloned next to this
# one as ../from-order-to-doorstep-app.
cd "$INFRA_DIR"
[ -d ../from-order-to-doorstep-app/src ] || { echo "Clone the app repository next to this one: ../from-order-to-doorstep-app"; exit 1; }
SAM_CONFIG="${INFRA_DIR}/samconfig.toml"
sam build --template-file templates/template.yaml --config-file "$SAM_CONFIG"
# SAM rejects "Key=" with an empty value, so only pass settings that are set;
# the rest fall back to the template defaults.
OVERRIDES=("Environment=${ENVIRONMENT}")
add() { [ -n "$2" ] && OVERRIDES+=("$1=$2") || true; }
add Rider1Email "${RIDER1_EMAIL:-}"
add Rider2Email "${RIDER2_EMAIL:-}"
add Rider3Email "${RIDER3_EMAIL:-}"
add Rider4Email "${RIDER4_EMAIL:-}"
add FrontendRepositoryUrl "${FRONTEND_REPOSITORY_URL:-}"
add FrontendBranch "${FRONTEND_BRANCH:-main}"
add AlarmEmail "${ALARM_EMAIL:-}"
sam deploy --config-env "$ENVIRONMENT" --config-file "$SAM_CONFIG" --no-fail-on-empty-changeset --parameter-overrides "${OVERRIDES[@]}"

APP_ID="$(output AmplifyAppId || true)"
if [ -n "$APP_ID" ] && [ "$APP_ID" != "None" ]; then
  aws amplify start-job --app-id "$APP_ID" --branch-name "${FRONTEND_BRANCH:-main}" --job-type RELEASE >/dev/null
  echo "Amplify build started. Web app: $(output WebAppUrl)"
fi
echo "API: $(output ApiUrl)"
