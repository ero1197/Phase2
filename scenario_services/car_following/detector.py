import pandas as pd
from shared.config import CAR_FOLLOWING_MAX_GAP, CAR_FOLLOWING_MAX_SPEED_DIFF


def detect_car_following(window: pd.DataFrame) -> bool:
    """
    First strong version:
    - Preceding vehicle must exist for most frames
    - Space_Headway must stay within threshold
    - Speed variation should be moderate
    """
    preceding_present_ratio = (window["Preceding"] > 0).mean()
    avg_gap = window["Space_Headway"].mean()
    speed_std = window["v_Vel"].std()

    if pd.isna(avg_gap):
        return False

    return (
        preceding_present_ratio >= 0.8 and
        avg_gap <= CAR_FOLLOWING_MAX_GAP and
        (pd.isna(speed_std) or speed_std <= CAR_FOLLOWING_MAX_SPEED_DIFF)
    )