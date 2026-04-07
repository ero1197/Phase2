"""
Results Aggregator Microservice (Cloud Run)
===========================================
Subscribes to ``ngsim-results`` via Pub/Sub push.
Collects detection results from all three scenario detector services
(congestion, lane-change, car-following) and provides a summary endpoint.

Results are kept in-memory for the /summary endpoint AND logged to
stdout (which Cloud Run persists in Cloud Logging), so results survive
even if the container restarts.

Architecture role:
  Pub/Sub: ngsim-results → [Results Aggregator] → /summary (HTTP GET)
"""
import json
from flask import Flask, request, jsonify

from shared.pubsub_utils import parse_pubsub_envelope

app = Flask(__name__)

# In-memory store (ephemeral – for live /summary queries).
# Production would use Firestore or BigQuery.
results: dict[str, list[dict]] = {
    "congestion": [],
    "lane_change": [],
    "car_following": [],
}

# Keep the instance alive between requests so /summary works
# Cloud Run min-instances=1 is set in deploy_all.sh for this service.


@app.route("/", methods=["POST"])
def collect_result():
    envelope = request.get_json(silent=True)

    if envelope and "message" in envelope:
        data, attributes = parse_pubsub_envelope(envelope)
    else:
        data = envelope or {}
        attributes = {}

    scenario_type = data.get("scenario_type", attributes.get("scenario_type", "unknown"))

    if scenario_type in results:
        results[scenario_type].append(data)

    # Structured log – persisted in Cloud Logging even if container restarts
    log_entry = {
        "severity": "INFO",
        "message": "scenario_detected",
        "scenario_type": scenario_type,
        "window_id": data.get("window_id"),
        "ego_vehicle_id": data.get("ego_vehicle_id"),
        "totals": {
            "congestion": len(results["congestion"]),
            "lane_change": len(results["lane_change"]),
            "car_following": len(results["car_following"]),
        },
    }
    print(json.dumps(log_entry))

    return jsonify({"status": "collected", "scenario_type": scenario_type}), 200


@app.route("/summary", methods=["GET"])
def summary():
    """Return aggregated counts and sample detections."""
    return jsonify(
        {
            "congestion_count": len(results["congestion"]),
            "lane_change_count": len(results["lane_change"]),
            "car_following_count": len(results["car_following"]),
            "total": sum(len(v) for v in results.values()),
            "samples": {
                k: v[:5] for k, v in results.items()
            },
        }
    ), 200


@app.route("/", methods=["GET"])
def health():
    return jsonify({"service": "results_aggregator", "status": "running"}), 200
