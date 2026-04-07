#!/usr/bin/env python3
"""
Integration test for the full NGSIM Phase 2 microservice pipeline.

Sends a trigger to the Preprocessing Service via HTTP POST, then
polls the Results Aggregator to confirm that scenario detections
are flowing through all services via Pub/Sub.

Usage:
    python run_cloud_test.py                         # default 10 000 rows
    python run_cloud_test.py 50000                   # custom sample
    python run_cloud_test.py 10000 <preproc_url> <results_url>
"""
import sys
import time
import json
import requests


# ── defaults (replace after deployment) ──────────────────────────
DEFAULT_PREPROCESSING_URL = "https://ngsim-preprocessing-1014595098634.northamerica-northeast2.run.app"
DEFAULT_RESULTS_URL = "https://ngsim-results-1014595098634.northamerica-northeast2.run.app"


def trigger_preprocessing(url: str, sample_size: int):
    print(f"Triggering preprocessing ({sample_size} rows) → {url}")
    resp = requests.post(url, json={"sample_size": sample_size}, timeout=600)
    print(f"  Status: {resp.status_code}")
    body = resp.json()
    print(f"  Response: {json.dumps(body, indent=2)}")
    return body


def check_results(url: str):
    resp = requests.get(f"{url}/summary", timeout=30)
    return resp.json()


def main():
    sample_size = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
    preproc_url = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_PREPROCESSING_URL
    results_url = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_RESULTS_URL

    # 1. Trigger
    trigger_preprocessing(preproc_url, sample_size)

    # 2. Poll results
    print("\nPolling results aggregator...")
    for tick in range(24):
        time.sleep(5)
        summary = check_results(results_url)
        total = summary.get("total", 0)
        print(
            f"  [{tick * 5:>3}s]  "
            f"congestion={summary.get('congestion_count', 0)}  "
            f"lane_change={summary.get('lane_change_count', 0)}  "
            f"car_following={summary.get('car_following_count', 0)}  "
            f"(total={total})"
        )
        if total > 0:
            print("\n  Results flowing!")

    # 3. Final summary
    print("\n── Final Summary ──")
    final = check_results(results_url)
    print(json.dumps(final, indent=2))


if __name__ == "__main__":
    main()
