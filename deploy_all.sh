#!/usr/bin/env bash
# ================================================================
#  deploy_all.sh – Build & deploy all NGSIM Phase 2 microservices
#  to Google Cloud Run, then wire Pub/Sub push subscriptions.
# ================================================================
set -euo pipefail

PROJECT_ID="${GCP_PROJECT:-cc-project-490301}"
REGION="${GCP_REGION:-northamerica-northeast2}"
GCS_BUCKET="${GCS_BUCKET:-ngsim-phase2-data}"

echo "=== NGSIM Phase 2 – Deploying microservices ==="
echo "    Project : $PROJECT_ID"
echo "    Region  : $REGION"
echo "    Bucket  : $GCS_BUCKET"
echo ""

# ── 0. Ensure default compute service account has needed roles ───
echo "=== Checking IAM permissions ==="
SA_EMAIL=$(gcloud iam service-accounts list \
  --project "$PROJECT_ID" \
  --filter="displayName:Compute Engine default" \
  --format="value(email)" 2>/dev/null || true)

if [ -n "$SA_EMAIL" ]; then
  for ROLE in roles/pubsub.publisher roles/pubsub.subscriber roles/storage.objectViewer; do
    gcloud projects add-iam-policy-binding "$PROJECT_ID" \
      --member="serviceAccount:$SA_EMAIL" \
      --role="$ROLE" \
      --quiet --condition=None 2>/dev/null \
      && echo "  Granted $ROLE to $SA_EMAIL" \
      || echo "  $ROLE already granted or error"
  done
else
  echo "  Could not find default compute SA – grant roles manually if needed"
fi
echo ""

# ── 1. Deploy preprocessing (needs more memory for GCS streaming) ─
echo "──────────────────────────────────────────────"
echo "Deploying ngsim-preprocessing"
echo "──────────────────────────────────────────────"

gcloud run deploy ngsim-preprocessing \
  --source . \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --memory 2Gi \
  --timeout 600 \
  --set-env-vars "GCP_PROJECT=$PROJECT_ID,FLASK_APP=preprocessing_pipeline.service,GCS_BUCKET=$GCS_BUCKET" \
  --allow-unauthenticated \
  --port 8080

echo "ngsim-preprocessing  ✓"
echo ""

# ── 2. Deploy detector services (lightweight) ───────────────────
DETECTORS=(
  "ngsim-congestion           scenario_services.congestion.service"
  "ngsim-lane-change          scenario_services.lane_change.service"
  "ngsim-car-following        scenario_services.car_following.service"
)

for entry in "${DETECTORS[@]}"; do
  read -r SVC MODULE <<< "$entry"
  echo "──────────────────────────────────────────────"
  echo "Deploying $SVC  (module=$MODULE)"
  echo "──────────────────────────────────────────────"

  gcloud run deploy "$SVC" \
    --source . \
    --region "$REGION" \
    --project "$PROJECT_ID" \
    --memory 512Mi \
    --timeout 300 \
    --set-env-vars "GCP_PROJECT=$PROJECT_ID,FLASK_APP=$MODULE" \
    --allow-unauthenticated \
    --port 8080

  echo "$SVC  ✓"
  echo ""
done

# ── 3. Deploy results aggregator (min-instances=1 to keep alive) ─
echo "──────────────────────────────────────────────"
echo "Deploying ngsim-results"
echo "──────────────────────────────────────────────"

gcloud run deploy ngsim-results \
  --source . \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --memory 512Mi \
  --timeout 300 \
  --min-instances 1 \
  --set-env-vars "GCP_PROJECT=$PROJECT_ID,FLASK_APP=scenario_services.results.service" \
  --allow-unauthenticated \
  --port 8080

echo "ngsim-results  ✓"
echo ""

# ── 4. Create Pub/Sub topics (idempotent) ────────────────────────
echo "=== Creating Pub/Sub topics ==="

gcloud pubsub topics create ngsim-windows --project "$PROJECT_ID" 2>/dev/null \
  && echo "  Created topic: ngsim-windows" \
  || echo "  Topic ngsim-windows already exists"

gcloud pubsub topics create ngsim-results --project "$PROJECT_ID" 2>/dev/null \
  && echo "  Created topic: ngsim-results" \
  || echo "  Topic ngsim-results already exists"

# ── 5. Get service URLs ──────────────────────────────────────────
url_of() {
  gcloud run services describe "$1" \
    --region "$REGION" --project "$PROJECT_ID" \
    --format 'value(status.url)'
}

CONGESTION_URL=$(url_of ngsim-congestion)
LANE_CHANGE_URL=$(url_of ngsim-lane-change)
CAR_FOLLOWING_URL=$(url_of ngsim-car-following)
RESULTS_URL=$(url_of ngsim-results)

# ── 6. Create or update push subscriptions ───────────────────────
echo "=== Creating Pub/Sub push subscriptions ==="

create_or_update_sub() {
  local SUB_NAME="$1" TOPIC="$2" PUSH_URL="$3"
  if gcloud pubsub subscriptions describe "$SUB_NAME" --project "$PROJECT_ID" &>/dev/null; then
    gcloud pubsub subscriptions modify-push-config "$SUB_NAME" \
      --push-endpoint="$PUSH_URL" --project "$PROJECT_ID"
    echo "  Updated: $SUB_NAME → $PUSH_URL"
  else
    gcloud pubsub subscriptions create "$SUB_NAME" \
      --topic="$TOPIC" \
      --push-endpoint="$PUSH_URL" \
      --ack-deadline=600 \
      --project "$PROJECT_ID"
    echo "  Created: $SUB_NAME → $PUSH_URL"
  fi
}

create_or_update_sub "ngsim-congestion-sub"    "ngsim-windows" "$CONGESTION_URL"
create_or_update_sub "ngsim-lane-change-sub"   "ngsim-windows" "$LANE_CHANGE_URL"
create_or_update_sub "ngsim-car-following-sub" "ngsim-windows" "$CAR_FOLLOWING_URL"
create_or_update_sub "ngsim-results-sub"       "ngsim-results" "$RESULTS_URL"

echo ""
echo "=== All services deployed and wired ==="
echo "  Preprocessing : $(url_of ngsim-preprocessing)"
echo "  Congestion    : $CONGESTION_URL"
echo "  Lane-Change   : $LANE_CHANGE_URL"
echo "  Car-Following : $CAR_FOLLOWING_URL"
echo "  Results       : $RESULTS_URL"
