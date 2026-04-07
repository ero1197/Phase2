import pandas as pd
from shared.config import WINDOW_SIZE, SPATIAL_MIN_Y, SPATIAL_MAX_Y


def add_frame_diff(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Frame_Diff"] = df.groupby("Vehicle_ID")["Frame_ID"].diff()
    return df


def keep_spatial_segment(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["Local_Y"] > SPATIAL_MIN_Y) & (df["Local_Y"] < SPATIAL_MAX_Y)].copy()


def extract_continuous_ego_windows(df: pd.DataFrame) -> list[pd.DataFrame]:
    """
    Build true 50-frame windows for each vehicle.
    A valid window must have strictly continuous Frame_ID values.
    """
    windows = []

    for vehicle_id, group in df.groupby("Vehicle_ID"):
        group = group.sort_values("Frame_ID").reset_index(drop=True)

        if len(group) < WINDOW_SIZE:
            continue

        for start in range(0, len(group) - WINDOW_SIZE + 1):
            window = group.iloc[start:start + WINDOW_SIZE].copy()

            frame_diffs = window["Frame_ID"].diff().iloc[1:]

            if (frame_diffs == 1).all():
                windows.append(window)

    return windows


def summarize_windows(windows: list[pd.DataFrame]) -> pd.DataFrame:
    rows = []

    for i, window in enumerate(windows):
        ego_vehicle = int(window["Vehicle_ID"].iloc[0])
        start_frame = int(window["Frame_ID"].iloc[0])
        end_frame = int(window["Frame_ID"].iloc[-1])
        start_time = int(window["Global_Time"].iloc[0])
        end_time = int(window["Global_Time"].iloc[-1])
        lane_start = int(window["Lane_ID"].iloc[0])
        lane_end = int(window["Lane_ID"].iloc[-1])
        avg_speed = float(window["v_Vel"].mean())

        rows.append({
            "window_id": i,
            "ego_vehicle_id": ego_vehicle,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "start_time": start_time,
            "end_time": end_time,
            "lane_start": lane_start,
            "lane_end": lane_end,
            "avg_speed": avg_speed
        })

    return pd.DataFrame(rows)