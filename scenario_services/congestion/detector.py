import pandas as pd
from shared.config import SLOW_TRAFFIC_SPEED_THRESHOLD


def detect_congestion(window: pd.DataFrame) -> bool:
    avg_speed = window["v_Vel"].mean()
    return avg_speed < SLOW_TRAFFIC_SPEED_THRESHOLD