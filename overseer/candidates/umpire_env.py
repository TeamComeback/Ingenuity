NAME = "umpire_env"
HYPOTHESIS = ("The plate umpire shifts run scoring; offset v2.7 by the umpire's earlier-2026 runs per game "
              "minus the league's over the same earlier games, shrunk hard (k=80), capped at 0.75 runs.")
SOURCE = "Public handicapping practice (Covers umpire guide; Action Network umpire tools). Pre-registered 2026-12-14 before running: min 10 prior ump games, k=80, cap 0.75; judged by the gate only."
import json, os, statistics as st
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_C = json.load(open(os.path.join(_ROOT, "data/season-2026/game-context.json")))["games_list"]
_IDX = {}
for c in _C:
    _IDX.setdefault((c["date"], c["away"].lower(), c["home"].lower()), []).append(c)
def predict(game, history):
    cs = _IDX.get((game["date"], game["away"].lower(), game["home"].lower()))
    if not cs or len(cs) != 1 or not cs[0].get("hp"): return None
    ump = cs[0]["hp"]
    prior = [c for c in _C if c["date"] < game["date"] and c.get("runs") is not None]
    mine = [c["runs"] for c in prior if c.get("hp") == ump]
    if len(mine) < 10: return None
    off = (st.mean(mine) - st.mean(c["runs"] for c in prior)) * len(mine) / (len(mine) + 80)
    return game["proj"]["model"] + max(-0.75, min(0.75, off))
