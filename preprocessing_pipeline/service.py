"""
Preprocessing Microservice (Cloud Run)
======================================
Receives a trigger via Pub/Sub push or direct HTTP POST.
Loads the NGSIM dataset from GCS, cleans it, extracts continuous
50-frame windows, and publishes each window to the ``ngsim-windows``
Pub/Sub topic so the downstream detector services can classify them.

Architecture role:
  Trigger -> [Preprocessing Service] -> Pub/Sub: ngsim-windows
"""
import traceback
from flask import Flask, request, jsonify

from shared.config import CLOUD_SAMPLE_SIZE, TOPIC_WINDOWS
from shared.pubsub_utils import publish_message, parse_pubsub_envelope
from preprocessing_pipeline.load_and_clean import load_data_from_gcs, clean_data
from preprocessing_pipeline.segment_windows import (
    add_frame_diff,
    keep_spatial_segment,
    extract_continuous_ego_windows,
)

app = Flask(__name__)


@app.route("/", methods=["POST"])
def process_trigger():
    """Entry point - triggered by Pub/Sub push or direct HTTP."""
    try:
        envelope = request.get_json(silent=True)

        if envelope and "message" in envelope:
            data, _ = parse_pubsub_envelope(envelope)
        else:
            data = envelope or {}

        sample_size = data.get("sample_size", CLOUD_SAMPLE_SIZE)

        # ── 1. Load from GCS & clean ────────────────────────────────
        print(f"Loading data from GCS (sample_size={sample_size})...")
        df = load_data_from_gcs(sample_size=sample_size)

        print("Cleaning data...")
        df = clean_data(df)
        df = add_frame_diff(df)
        df = keep_spatial_segment(df)

        # ── 2. Extract continuous windows ────────────────────────────
        print("Extracting continuous 50-frame ego windows...")
        windows = extract_continuous_ego_windows(df)
        total = len(windows)
        print(f"Total continuous windows: {total}")

        if total == 0:
            result = {"status": "no_windows_found", "sample_size": sample_size}
            print(f"WARNING: {result}")
            return jsonify(result), 200

        # ── 3. Publish windows to Pub/Sub (cap to avoid flooding) ─────
        max_publish = data.get("max_publish", 200)
        publish_limit = min(total, max_publish)
        print(f"Publishing {publish_limit} of {total} windows...")

        published = 0
        errors = 0
        for i, window in enumerate(windows[:publish_limit]):
            try:
                window_payload = {
                    "window_id": i,
                    "ego_vehicle_id": int(window["Vehicle_ID"].iloc[0]),
                    "start_frame": int(window["Frame_ID"].iloc[0]),
                    "end_frame": int(window["Frame_ID"].iloc[-1]),
                    "records": window.to_dict(orient="records"),
                }

                publish_message(
                    TOPIC_WINDOWS,
                    window_payload,
                    attributes={"window_id": str(i), "stage": "detect"},
                )
                published += 1

            except Exception as pub_err:
                errors += 1
                if errors <= 3:
                    print(f"  ERROR publishing window {i}: {pub_err}")

            if published % 100 == 0 and published > 0:
                print(f"  Published {published}/{total} windows")

        result = {
            "status": "preprocessing_complete",
            "total_windows": total,
            "published": published,
            "errors": errors,
        }
        print(f"Done: {result}")
        return jsonify(result), 200

    except Exception as e:
        error_msg = traceback.format_exc()
        print(f"FATAL ERROR: {error_msg}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/", methods=["GET"])
def health():
    return jsonify({"service": "preprocessing", "status": "running"}), 200
