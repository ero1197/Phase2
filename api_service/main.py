"""
Legacy single-endpoint API (kept for backward compatibility).
Phase 2 uses the microservices in preprocessing_pipeline/service.py
and scenario_services/*/service.py instead.
"""
from flask import Flask, request, jsonify
import base64
import json

app = Flask(__name__)


@app.route("/", methods=["POST"])
def process_message():
    """Accept a Pub/Sub push or direct HTTP trigger and run the
    local pipeline (non-microservice mode)."""
    envelope = request.get_json(silent=True)

    if not envelope:
        return jsonify({"error": "No message received"}), 400

    pubsub_message = envelope.get("message", {})
    data = pubsub_message.get("data")

    if data:
        decoded = base64.b64decode(data).decode("utf-8")
        print(f"Received Pub/Sub message: {decoded}")

    # Import here to avoid loading heavy deps at container start
    from run_local_test import main as run_pipeline
    run_pipeline()

    return jsonify({"status": "processing_complete"}), 200


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"service": "ngsim-phase2-legacy", "status": "running"}), 200
