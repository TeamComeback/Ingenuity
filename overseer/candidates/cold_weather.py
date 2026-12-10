NAME = "cold_weather"
HYPOTHESIS = "v2.7 runs high below 65F (audit: -1.8 runs, n=23); a learned offset for cold games fixes it."
SOURCE = "Overseer audit 2026-12-10, temperature segment. Found by searching 4 buckets: treat as a lead, not a finding."
from _helpers import seg_offset, snap
def predict(game, history):
    return seg_offset(game, history, lambda g: snap(g).get("temp") is not None and snap(g)["temp"] < 65, min_n=8, shrink=10)
