NAME = "hot_weather"
HYPOTHESIS = "v2.7 runs low on 85F+ games; a learned offset for hot games fixes it."
SOURCE = "Owner's note: 'systematic low-bias on hot-weather slates' (Jul 2026)."
from _helpers import seg_offset, snap
def predict(game, history):
    return seg_offset(game, history, lambda g: (snap(g).get("temp") or 0) >= 85)
