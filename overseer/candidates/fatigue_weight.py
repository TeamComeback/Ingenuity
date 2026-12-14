NAME = "fatigue_weight"
HYPOTHESIS = ("v2.7 under-weights bullpen fatigue (aFat+hFat); a walk-forward least-squares slope of v2.7's error on "
              "combined fatigue, shrunk 50%, adjusts the total. Market is thought slow to price pen availability.")
SOURCE = "Charter research priority (bullpen availability); pre-registered 2026-12-14: min 60 prior games, slope shrunk x0.5, cap 1.0 run."
snap = lambda g: g["proj"]["snap"]
def _f(g):
    s = snap(g); a, h = s.get("aFat"), s.get("hFat")
    return None if a is None or h is None else a + h
def predict(game, history):
    x0 = _f(game)
    if x0 is None: return None
    pts = [(_f(h), h["final"] - h["proj"]["model"]) for h in history if _f(h) is not None]
    if len(pts) < 60: return None
    mx = sum(p[0] for p in pts)/len(pts); my = sum(p[1] for p in pts)/len(pts)
    vx = sum((p[0]-mx)**2 for p in pts)
    if vx <= 0: return None
    b = sum((p[0]-mx)*(p[1]-my) for p in pts)/vx * 0.5
    return game["proj"]["model"] + max(-1.0, min(1.0, b*(x0-mx)))
