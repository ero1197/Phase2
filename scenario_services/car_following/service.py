"""
Car-Following Detector Microservice (Cloud Run)
================================================
Subscribes to ``ngsim-windows`` via Pub/Sub push.
Checks whether the ego vehicle is in a stable car-following situation
(preceding vehicle present, small gap, moderate speed variation).
Publishes positive detections to ``ngsim-results``.

Architecture role:
  Pub/Sub: ngsim-windows → [Car-Following Service] → Pub/Sub: ngsim-results
"""
from flask import Flask, request, jsonify
import pandas as pd

from shared.config import TOPIC_RESULTS
from shared.pubsub_utils import publish_message, parse_pubsub_envelope
from scenario_services.car_following.detector import detect_car_following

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
    detected = detect_car_following(window_df)

    if detected:
        result = {
            "window_id": window_id,
            "ego_vehicle_id": data.get("ego_vehicle_id"),
            "start_frame": data.get("start_frame"),
            "end_frame": data.get("end_frame"),
            "scenario_type": "car_following",
            "detected": True,
            "avg_gap": round(float(window_df["Space_Headway"].mean()), 4),
            "speed_std": round(float(window_df["v_Vel"].std()), 4),
        }
        publish_message(
            TOPIC_RESULTS,
            result,
            attributes={"scenario_type": "car_following", "stage": "result"},
        )

    return jsonify({"window_id": window_id, "detected": detected}), 200


@app.route("/", methods=["GET"])
def health():
    return jsonify({"service": "car_following_detector", "status": "running"}), 200
