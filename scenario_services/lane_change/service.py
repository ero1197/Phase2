"""
Lane-Change Detector Microservice (Cloud Run)
==============================================
Subscribes to ``ngsim-windows`` via Pub/Sub push.
Detects whether the ego vehicle changes lane within the 50-frame window.
Publishes positive detections to ``ngsim-results``.

Architecture role:
  Pub/Sub: ngsim-windows → [Lane-Change Service] → Pub/Sub: ngsim-results
"""
from flask import Flask, request, jsonify
import pandas as pd

from shared.config import TOPIC_RESULTS
from shared.pubsub_utils import publish_message, parse_pubsub_envelope
from scenario_services.lane_change.detector import detect_lane_change

app = Flask(__name__)


@app.route("/", methods=["POST"])
def process_window():
    envelope = request.get_json(silent=True)

    if envelope and "message" in envelope:
        data, attributes = parse_pubsub_envelope(envelope)
    else:
        data = envelope or {}
        attributes = {}

    window_id = data.get("window_id")
    records = data.get("records", [])

    if not records:
        return jsonify({"status": "no_data"}), 200

    window_df = pd.DataFrame(records)
    detected = detect_lane_change(window_df)

    if detected:
        result = {
            "window_id": window_id,
            "ego_vehicle_id": data.get("ego_vehicle_id"),
            "start_frame": data.get("start_frame"),
            "end_frame": data.get("end_frame"),
            "scenario_type": "lane_change",
            "detected": True,
            "lanes_used": sorted(window_df["Lane_ID"].unique().tolist()),
        }
        publish_message(
            TOPIC_RESULTS,
            result,
            attributes={"scenario_type": "lane_change", "stage": "result"},
        )

    return jsonify({"window_id": window_id, "detected": detected}), 200


@app.route("/", methods=["GET"])
def health():
    return jsonify({"service": "lane_change_detector", "status": "running"}), 200
