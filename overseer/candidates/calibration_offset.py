NAME = "calibration_offset"
HYPOTHESIS = "v2.7 ran ~0.25 runs low in 2026; adding the running mean error of earlier games fixes the bias."
SOURCE = "Owner's planned offseason calibration change; HQ backtest PR #3 (rejected there)."
from _helpers import seg_offset
def predict(game, history):
    return seg_offset(game, history, lambda g: True, min_n=50)
