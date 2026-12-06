"""Features common to PaySim training and online scoring."""

import numpy as np


MODEL_FEATURES = ("log_amount", "hour_sin", "hour_cos", "is_cash_out")


def make_features(amount, hour, is_cash_out) -> np.ndarray:
    angle = np.asarray(hour) * (2 * np.pi / 24)
    return np.column_stack((np.log1p(amount), np.sin(angle), np.cos(angle), is_cash_out)).astype(np.float32)
