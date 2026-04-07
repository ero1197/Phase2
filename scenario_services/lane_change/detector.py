import pandas as pd


def detect_lane_change(window: pd.DataFrame) -> bool:
    return window["Lane_ID"].nunique() > 1