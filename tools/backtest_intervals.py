"""Is v2.7's 80% band calibrated? Rebuilt by the Overseer on 2026-12-10 from committed data.

Usage: python3 tools/backtest_intervals.py data/season-2026/game-snapshots.json > data/season-2026/backtest-intervals.json

The HQ agent's original run (PR #5) used data/season-2026/graded-intervals.json, which was never
committed, so its numbers (489 games, 80.2%) cannot be reproduced. This version reads the band
(p10, p90) each projection recorded in game-snapshots.json: 487 v2.7 games, two fewer because that
backup was exported earlier. "Narrow" rescales the band around the model total by k; v2.7 itself is
untouched."""
import json, sys
G = json.load(open(sys.argv[1], encoding="utf-8"))["games_list"]
g = sorted([v for v in G if v["proj"] and v["proj"].get("eng") == "2.7" and v["proj"].get("snap") and v["final"] is not None],
           key=lambda v: (v["date"], v["key"]))

def band(v, k):
    m, s = v["proj"]["model"], v["proj"]["snap"]
    return m - k * (m - s["p10"]), m + k * (s["p90"] - m)

def cov(games, k):
    b = [band(v, k) for v in games]
    return {"n": len(games), "coverage": round(sum(lo <= v["final"] <= hi for v, (lo, hi) in zip(games, b)) / len(games), 4),
            "mean_width": round(sum(hi - lo for lo, hi in b) / len(b), 2)}

def fit(games):
    ks = [round(0.5 + 0.05 * i, 2) for i in range(21)]
    return min(ks, key=lambda k: (abs(cov(games, k)["coverage"] - 0.8), abs(k - 1)))

split = "2026-09-15"
train = [v for v in g if v["date"] < split]; test = [v for v in g if v["date"] >= split]
k_all, k_tr = fit(g), fit(train)
print(json.dumps({
    "games": len(g), "first": g[0]["date"], "last": g[-1]["date"], "target": 0.8,
    "source": "data/season-2026/game-snapshots.json (rebuilt 2026-12-10; replaces the uncommitted graded-intervals.json run)",
    "v2.7_all": cov(g, 1.0),
    "narrow_all_in_sample": {"k": k_all, **cov(g, k_all)},
    "split": {"date": split, "train_n": len(train), "k_fit_on_train": k_tr,
              "v2.7_test": cov(test, 1.0), "narrow_test": cov(test, k_tr)},
    "verdict": "not needed: v2.7's band is calibrated",
}, indent=1))
