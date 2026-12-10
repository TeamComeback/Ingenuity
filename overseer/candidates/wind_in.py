NAME = "wind_in"
HYPOTHESIS = "v2.7 under-weights wind blowing in at 5+ mph (audit: -0.7 runs); a learned offset fixes it."
SOURCE = "Overseer audit 2026-12-10, wind segment."
from _helpers import seg_offset, snap
def predict(game, history):
    return seg_offset(game, history, lambda g: (snap(g).get("windOut") or 0) <= -5)
