NAME = "market_blend"
HYPOTHESIS = "Blending v2.7 with the posted total it was run against (weight learned from earlier games) beats either alone."
SOURCE = "Standard forecasting practice: markets aggregate information a component model lacks."
def predict(game, history):
    L = game["proj"].get("atLine")
    if L is None: return None
    h = [x for x in history if x["proj"].get("atLine") is not None]
    if len(h) < 60: return None
    # least-squares weight on the model in final ~ w*model + (1-w)*line, clipped to [0, 1]
    num = sum((x["final"] - x["proj"]["atLine"]) * (x["proj"]["model"] - x["proj"]["atLine"]) for x in h)
    den = sum((x["proj"]["model"] - x["proj"]["atLine"]) ** 2 for x in h)
    w = max(0.0, min(1.0, num / den)) if den else 1.0
    return w * game["proj"]["model"] + (1 - w) * L
