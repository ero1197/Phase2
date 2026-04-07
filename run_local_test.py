from pathlib import Path

from shared.config import DATA_FILE
from preprocessing_pipeline.load_and_clean import load_data, clean_data
from preprocessing_pipeline.segment_windows import (
    add_frame_diff,
    keep_spatial_segment,
    extract_continuous_ego_windows,
    summarize_windows
)
from scenario_services.congestion.detector import detect_congestion
from scenario_services.lane_change.detector import detect_lane_change
from scenario_services.car_following.detector import detect_car_following


OUTPUT_DIR = Path("outputs/scenario_samples")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def save_window(window, scenario_type, index):
    filename = OUTPUT_DIR / f"{scenario_type}_window_{index}.csv"
    window.to_csv(filename, index=False)


def main():
    print("Loading data...")
    df = load_data(DATA_FILE)

    print("Cleaning data...")
    df = clean_data(df)

    print("Adding frame differences...")
    df = add_frame_diff(df)

    print("Filtering spatial segment...")
    df = keep_spatial_segment(df)

    print("Extracting continuous 50-frame ego windows...")
    windows = extract_continuous_ego_windows(df)

    print(f"Total continuous windows: {len(windows)}")

    congestion_count = 0
    lane_change_count = 0
    car_following_count = 0

    saved_congestion = 0
    saved_lane_change = 0
    saved_car_following = 0

    for window in windows:
        if detect_congestion(window):
            congestion_count += 1
            if saved_congestion < 5:
                save_window(window, "congestion", saved_congestion)
                saved_congestion += 1

        if detect_lane_change(window):
            lane_change_count += 1
            if saved_lane_change < 5:
                save_window(window, "lane_change", saved_lane_change)
                saved_lane_change += 1

        if detect_car_following(window):
            car_following_count += 1
            if saved_car_following < 5:
                save_window(window, "car_following", saved_car_following)
                saved_car_following += 1

    print(f"Congestion windows: {congestion_count}")
    print(f"Lane change windows: {lane_change_count}")
    print(f"Car-following windows: {car_following_count}")

    summary = summarize_windows(windows)
    print(summary.head())


if __name__ == "__main__":
    main()