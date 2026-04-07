import os

# ── Data ────────────────────────────────────────────────────────────
# Local path (used by run_local_test.py)
DATA_FILE = os.environ.get(
    "DATA_FILE",
    "data/Next_Generation_Simulation_(NGSIM)_Vehicle_Trajectories_and_Supporting_Data_20260315.csv",
)

# GCS path (used by cloud services)
GCS_BUCKET = os.environ.get("GCS_BUCKET", "ngsim-phase2-data")
GCS_BLOB = os.environ.get(
    "GCS_BLOB",
    "Next_Generation_Simulation_(NGSIM)_Vehicle_Trajectories_and_Supporting_Data_20260315.csv",
)

# ── Processing Parameters ───────────────────────────────────────────
FRAME_RATE = 10
WINDOW_SECONDS = 5
WINDOW_SIZE = FRAME_RATE * WINDOW_SECONDS  # 50 frames

SPATIAL_MIN_Y = 100
SPATIAL_MAX_Y = 800

# ── Scenario Detection Thresholds ───────────────────────────────────
SLOW_TRAFFIC_SPEED_THRESHOLD = 10       # m/s – below this = congestion
CAR_FOLLOWING_MAX_GAP = 100             # metres
CAR_FOLLOWING_MAX_SPEED_DIFF = 5        # m/s std-dev

# ── GCP / Pub/Sub ───────────────────────────────────────────────────
GCP_PROJECT = os.environ.get("GCP_PROJECT", "cc-project-490301")
GCP_REGION = os.environ.get("GCP_REGION", "northamerica-northeast2")

TOPIC_WINDOWS = "ngsim-windows"         # preprocessing → detectors
TOPIC_RESULTS = "ngsim-results"         # detectors → results aggregator

SUB_CONGESTION = "ngsim-congestion-sub"
SUB_LANE_CHANGE = "ngsim-lane-change-sub"
SUB_CAR_FOLLOWING = "ngsim-car-following-sub"
SUB_RESULTS = "ngsim-results-sub"

# ── Cloud Run ───────────────────────────────────────────────────────
CLOUD_SAMPLE_SIZE = int(os.environ.get("CLOUD_SAMPLE_SIZE", "200000"))
