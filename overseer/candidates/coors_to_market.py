NAME = "coors_to_market"
HYPOTHESIS = "The model is not trusted at Coors; at Coors, defer to the posted total the projection was run against."
SOURCE = "Owner's note: 'explicitly not trusted at Coors Field'."
def predict(game, history):
    s = game["proj"]["snap"]
    if "coors" in (s.get("park") or "").lower() and game["proj"].get("atLine") is not None:
        return float(game["proj"]["atLine"])
    return None
