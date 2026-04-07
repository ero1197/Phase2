import pandas as pd
from google.cloud import storage

from shared.config import GCS_BUCKET, GCS_BLOB, CLOUD_SAMPLE_SIZE


def load_data(file_path: str) -> pd.DataFrame:
    """Load from a local CSV file (used by run_local_test.py)."""
    df = pd.read_csv(file_path, low_memory=False)
    return df


def load_data_from_gcs(sample_size: int = CLOUD_SAMPLE_SIZE) -> pd.DataFrame:
    """Stream the CSV from GCS and read only ``sample_size`` rows.

    Uses blob.open() to stream the file rather than downloading the
    entire 2.1 GB into memory.  pandas reads only the first
    ``sample_size`` rows from the stream, keeping memory well under
    the Cloud Run container limit.
    """
    print(f"Streaming from gs://{GCS_BUCKET}/{GCS_BLOB}  (nrows={sample_size}) ...")
    client = storage.Client()
    bucket = client.bucket(GCS_BUCKET)
    blob = bucket.blob(GCS_BLOB)

    # blob.open() gives a file-like stream – no full download needed
    with blob.open("r") as f:
        df = pd.read_csv(f, low_memory=False, nrows=sample_size)

    print(f"  Loaded {len(df)} rows from GCS stream")
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    numeric_cols = [
        "Vehicle_ID", "Frame_ID", "Global_Time",
        "Local_X", "Local_Y", "v_Vel", "v_Acc",
        "Lane_ID", "Preceding", "Following",
        "Space_Headway", "Time_Headway",
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(
        subset=["Vehicle_ID", "Frame_ID", "Global_Time", "Local_Y", "v_Vel", "Lane_ID"]
    )
    df = df.sort_values(["Vehicle_ID", "Frame_ID"]).reset_index(drop=True)
    return df
