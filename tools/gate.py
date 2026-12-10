"""The Overseer's promotion gate. Every idea that would change Ingenuity's projected total
must pass here before it touches the engine.

Usage:
  python3 tools/gate.py overseer/candidates/<name>.py          # one candidate
  python3 tools/gate.py --all                                  # every candidate, rewrites overseer/results/

A candidate is a small Python file defining:
  NAME        short id
  HYPOTHESIS  one sentence: what it changes and why it should help
  SOURCE      where the idea came from (owner, agent, paper/URL, audit finding)
  def predict(game, history) -> float | None
      game     one record from data/season-2026/game-snapshots.json (inputs, prices, weather, model)
      history  every earlier-dated game WITH its final score; the candidate may learn only from these
      return   the candidate's projected total, or None to leave v2.7's number unchanged

Stage 1 (this script, 2026 replay, walk-forward). PASS needs ALL of:
  1. mean absolute error better than v2.7 on all games, and on BOTH halves of the season;
  2. bootstrap probability that it truly improves error >= 0.90;
  3. no worse than v2.7 picking over/under against the CLOSING line (games with a close);
  4. it changes at least 5% of games (an idea that does nothing is not an improvement).
Stage 1 is necessary, not sufficient: every 2026 idea was written after seeing 2026, so the
replay is not a clean test. A Stage-1 pass earns SHADOW status only. Promotion into the
engine needs Stage 2: the same rule on >= 150 live 2027 games with captured closes,
run in shadow beside the live model. See overseer/CHARTER.md.
"""
import importlib.util, json, random, statistics as st, sys, glob, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "data/season-2026/game-snapshots.json")
REG_END = "2026-09-27"


def load_games():
    G = json.load(open(SNAP, encoding="utf-8"))["games_list"]
    return [g for g in G if g["proj"] and g["proj"].get("eng") == "2.7" and g["proj"].get("snap")
            and g["proj"]["model"] is not None and g["final"] is not None and g["date"] <= REG_END]


def load_candidate(path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for a in ("NAME", "HYPOTHESIS", "SOURCE", "predict"):
        if not hasattr(m, a): raise SystemExit(f"{path}: missing {a}")
    return m


def ou_hit(games, proj):
    hit = n = 0
    for g, p in zip(games, proj):
        if not g["close"]: continue
        L = g["close"]["line"]
        if g["final"] == L or p == L: continue
        n += 1; hit += (p > L) == (g["final"] > L)
    return hit, n


def evaluate(cand, games):
    games = sorted(games, key=lambda g: (g["date"], g["key"]))
    base, new = [], []
    for i, g in enumerate(games):
        hist = [h for h in games[:i] if h["date"] < g["date"]]
        b = g["proj"]["model"]
        p = cand.predict(g, hist)
        base.append(b); new.append(b if p is None else float(p))
    eb = [abs(g["final"] - b) for g, b in zip(games, base)]
    en = [abs(g["final"] - p) for g, p in zip(games, new)]
    half = len(games) // 2
    d = [x - y for x, y in zip(eb, en)]           # positive = candidate better
    random.seed(11)
    boots = [st.mean(random.choices(d, k=len(d))) for _ in range(4000)]
    p_better = sum(x > 0 for x in boots) / len(boots)
    hb, nb = ou_hit(games, base); hn, nn = ou_hit(games, new)
    changed = sum(abs(p - b) > 1e-9 for p, b in zip(new, base)) / len(games)
    r = {
        "name": cand.NAME, "hypothesis": cand.HYPOTHESIS, "source": cand.SOURCE,
        "games": len(games), "first": games[0]["date"], "last": games[-1]["date"],
        "changed_share": round(changed, 3),
        "mae_v27": round(st.mean(eb), 4), "mae_candidate": round(st.mean(en), 4),
        "mae_first_half": [round(st.mean(eb[:half]), 4), round(st.mean(en[:half]), 4)],
        "mae_second_half": [round(st.mean(eb[half:]), 4), round(st.mean(en[half:]), 4)],
        "p_improves": round(p_better, 3),
        "ou_vs_close_v27": [hb, nb, round(hb / nb, 4) if nb else None],
        "ou_vs_close_candidate": [hn, nn, round(hn / nn, 4) if nn else None],
    }
    checks = {
        "better_overall": r["mae_candidate"] < r["mae_v27"],
        "better_both_halves": r["mae_first_half"][1] < r["mae_first_half"][0] and r["mae_second_half"][1] < r["mae_second_half"][0],
        "p_improves_ge_0.90": p_better >= 0.90,
        "ou_vs_close_not_worse": (hn / nn if nn else 0) >= (hb / nb if nb else 0),
        "changes_ge_5pct": changed >= 0.05,
    }
    r["checks"] = checks
    r["stage1"] = "PASS -> shadow in 2027" if all(checks.values()) else "REJECT"
    return r


def main(argv):
    games = load_games()
    paths = sorted([p for p in glob.glob(os.path.join(ROOT, "overseer/candidates/*.py")) if not os.path.basename(p).startswith("_")]) if argv[1:] == ["--all"] else argv[1:]
    if not paths: raise SystemExit(__doc__)
    out = []
    for p in paths:
        r = evaluate(load_candidate(p), games); out.append(r)
        if argv[1:] == ["--all"]:
            json.dump(r, open(os.path.join(ROOT, "overseer/results", r["name"] + ".json"), "w"), indent=1)
        print(f'{r["stage1"]:<24} {r["name"]:<28} MAE {r["mae_v27"]} -> {r["mae_candidate"]}  P(better) {r["p_improves"]}  '
              f'O/U vs close {r["ou_vs_close_v27"][2]} -> {r["ou_vs_close_candidate"][2]}  changed {r["changed_share"]:.0%}')
    return out


if __name__ == "__main__":
    main(sys.argv)
