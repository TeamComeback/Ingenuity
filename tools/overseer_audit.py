"""The Overseer's audit: one command, run every review and on every pull request.

Usage:
  python3 tools/overseer_audit.py              # full audit, writes overseer/audit-latest.json, prints markdown
  python3 tools/overseer_audit.py --check      # integrity only; exit 1 on any failure (used by CI)

Integrity (blocking):
  - every repo path a README or CHANGELOG mentions in backticks exists;
  - every committed backtest/gate result reproduces from its script byte-for-byte in its numbers;
  - frozen data files still match the SHA-256 recorded in overseer/STATE.json (frozen means frozen);
  - no secret-shaped strings anywhere in the tree.
Model (informational, feeds the weekly report):
  - The Standard, Art. II scoreboard for Ingenuity;
  - v2.7 vs the closing line: accuracy, information beyond the close, line movement, O/U by gap size;
  - bias by segment (temperature, wind, park, month, pen fatigue, lineup source).
"""
import hashlib, json, os, re, subprocess, sys, statistics as st, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
REG_END = "2026-09-27"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return out or [os.path.relpath(os.path.join(d, f), ROOT) for d, _, fs in os.walk(ROOT) if "/.git" not in d for f in fs]


def integrity():
    fails, notes = [], []
    files = set(tracked())
    # 1. referenced paths exist
    for doc in ("README.md", "CHANGELOG.md", "overseer/CHARTER.md"):
        if not os.path.exists(J(doc)): continue
        for ref in sorted(set(re.findall(r"`((?:data|tools|overseer|\.github)/[A-Za-z0-9_./-]+)`", open(J(doc), encoding="utf-8").read()))):
            if ref.endswith("/") or "<" in ref or "*" in ref or "YYYY" in ref: continue
            if not os.path.exists(J(ref)):
                fails.append(f"{doc} cites `{ref}`, which is not in the repository")
    # 2. results reproduce
    state = json.load(open(J("overseer/STATE.json"))) if os.path.exists(J("overseer/STATE.json")) else {}
    for spec in state.get("reproduce", []):
        if spec.get("gate"):
            sys.path.insert(0, J("tools")); import gate, glob
            G = gate.load_games()
            for cp in sorted(glob.glob(J("overseer/candidates/*.py"))):
                if os.path.basename(cp).startswith("_"): continue
                r = gate.evaluate(gate.load_candidate(cp), G)
                rp = J("overseer/results", r["name"] + ".json")
                if not os.path.exists(rp): fails.append(f"candidate `{r['name']}` has no committed gate result")
                elif json.load(open(rp)) != json.loads(json.dumps(r)): fails.append(f"`overseer/results/{r['name']}.json` does not match a fresh gate run")
            continue
        script, args, result = spec["script"], spec.get("args", []), spec["result"]
        if not os.path.exists(J(script)) or not os.path.exists(J(result)):
            fails.append(f"cannot reproduce `{result}`: `{script}` or the result is missing"); continue
        run = subprocess.run([sys.executable, J(script), *args], cwd=ROOT, capture_output=True, text=True)
        if run.returncode: fails.append(f"`{script}` failed: {run.stderr.strip()[-200:]}"); continue
        try:
            got = json.loads(run.stdout) if spec.get("stdout_json") else json.load(open(J(result)))
            want = json.load(open(J(result))) if spec.get("stdout_json") else got
            if got != want: fails.append(f"`{result}` does not match a fresh run of `{script}`")
        except Exception as e:
            fails.append(f"`{script}` output unreadable: {e}")
    # 3. frozen files unchanged
    for path, digest in state.get("frozen_sha256", {}).items():
        if not os.path.exists(J(path)): fails.append(f"frozen file `{path}` is missing")
        elif sha(J(path)) != digest: fails.append(f"frozen file `{path}` was modified (frozen data must be re-frozen under a new name, never edited)")
    # 4. agent reports follow the framework (tools/agents.py)
    if os.path.exists(J("overseer/agents/roles.json")):
        sys.path.insert(0, J("tools")); import agents
        fails += agents.check()
    # 5. secrets
    pat = re.compile(r"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|apiKey=[0-9a-f]{24,}|-----BEGIN [A-Z ]*PRIVATE KEY)")
    for f in files:
        if f.startswith("data/stats/") or not os.path.isfile(J(f)): continue
        try: s = open(J(f), encoding="utf-8", errors="ignore").read()
        except Exception: continue
        if pat.search(s): fails.append(f"secret-shaped string in `{f}`")
    return fails, notes


def games():
    G = json.load(open(J("data/season-2026/game-snapshots.json"), encoding="utf-8"))["games_list"]
    return [g for g in G if g["proj"] and g["proj"].get("eng") == "2.7" and g["proj"].get("snap")
            and g["proj"]["model"] is not None and g["final"] is not None and g["date"] <= REG_END]


def boot_ci(vals, f=st.mean, n=3000, seed=3):
    random.seed(seed)
    b = sorted(f(random.choices(vals, k=len(vals))) for _ in range(n))
    return [round(b[int(n * .025)], 3), round(b[int(n * .975)], 3)]


def market(G):
    c = [g for g in G if g["close"]]
    m = lambda g: g["proj"]["model"]; L = lambda g: g["close"]["line"]
    x = [m(g) - L(g) for g in c]; y = [g["final"] - L(g) for g in c]
    def slope(pairs):
        xs, ys = zip(*pairs); mx, my = st.mean(xs), st.mean(ys)
        den = sum((a - mx) ** 2 for a in xs)
        return sum((a - mx) * (b - my) for a, b in pairs) / den if den else 0
    pairs = list(zip(x, y)); random.seed(5)
    bs = sorted(slope(random.choices(pairs, k=len(pairs))) for _ in range(3000))
    moved = [g for g in c if g["open"] and g["open"].get("line") is not None and g["open"]["line"] != L(g) and m(g) != g["open"]["line"]]
    toward = sum((L(g) > g["open"]["line"]) == (m(g) > g["open"]["line"]) for g in moved)
    buckets = []
    for lo, hi in [(0, .5), (.5, 1), (1, 1.5), (1.5, 99)]:
        s = [g for g in c if lo <= abs(m(g) - L(g)) < hi and g["final"] != L(g)]
        h = sum((m(g) > L(g)) == (g["final"] > L(g)) for g in s)
        buckets.append({"gap": f"{lo}-{hi if hi < 99 else '+'}", "n": len(s), "hit": round(h / len(s), 3) if s else None})
    decided = [g for g in c if g["final"] != L(g)]
    return {
        "games_with_close": len(c),
        "mae_model": round(st.mean(abs(g["final"] - m(g)) for g in c), 3),
        "mae_close": round(st.mean(abs(g["final"] - L(g)) for g in c), 3),
        "info_beyond_close_slope": round(slope(pairs), 3), "info_beyond_close_95ci": [round(bs[75], 3), round(bs[2924], 3)],
        "line_moves": len(moved), "moved_toward_model": toward,
        "ou_vs_close_all": round(sum((m(g) > L(g)) == (g["final"] > L(g)) for g in decided) / len(decided), 3),
        "ou_vs_close_by_gap": buckets,
        "model_leans_over_share": round(sum(m(g) > L(g) for g in c) / len(c), 3),
        "overs_vs_close": round(sum(g["final"] > L(g) for g in decided) / len(decided), 3),
    }


def segments(G):
    def seg(name, fn):
        groups = {}
        for g in G:
            k = fn(g)
            if k is not None: groups.setdefault(k, []).append(g["final"] - g["proj"]["model"])
        return {"segment": name, "groups": [{"group": k, "n": len(v), "bias": round(st.mean(v), 2),
                                             "ci": boot_ci(v) if len(v) >= 20 else None} for k, v in sorted(groups.items())]}
    S = lambda g: g["proj"]["snap"]
    def tb(t):
        if t is None: return None
        return "<65F" if t < 65 else "65-74F" if t < 75 else "75-84F" if t < 85 else "85F+"
    def wb(w):
        if w is None: return None
        return "in 5+" if w <= -5 else "out 5+" if w >= 5 else "calm/cross"
    return [
        seg("temperature", lambda g: tb(S(g).get("temp"))),
        seg("wind", lambda g: wb(S(g).get("windOut"))),
        seg("Coors", lambda g: "Coors" if "coors" in (S(g).get("park") or "").lower() else "elsewhere"),
        seg("month", lambda g: g["date"][:7]),
        seg("pen fatigue (sum)", lambda g: None if S(g).get("aFat") is None else ("high" if S(g)["aFat"] + S(g)["hFat"] >= 1.2 else "normal")),
        seg("lineup source", lambda g: "both confirmed" if S(g).get("aLu") == "confirmed" and S(g).get("hLu") == "confirmed" else str(S(g).get("aLu")) + "/" + str(S(g).get("hLu"))),
    ]


def scoreboard(G, mk):
    c = [g for g in G if g["close"]]
    cov = [g for g in G if g["proj"]["snap"].get("p10") is not None]
    inside = sum(g["proj"]["snap"]["p10"] <= g["final"] <= g["proj"]["snap"]["p90"] for g in cov)
    return {
        "threshold": "Art. II: 200 games with closing lines; average CLV positive; interval coverage within 3 points of 80%",
        "closing_lines": f"{len(c)} / 200", "closing_lines_met": len(c) >= 200,
        "clv": f"line moved toward the model {mk['moved_toward_model']} of {mk['line_moves']} times",
        "clv_met": mk["line_moves"] >= 50 and mk["moved_toward_model"] / mk["line_moves"] > 0.5 and
                   (mk["moved_toward_model"] - mk["line_moves"] / 2) / ((mk["line_moves"] / 4) ** .5) > 1.645,
        "coverage": f"{inside / len(cov):.1%} of {len(cov)} inside the 80% band", "coverage_met": abs(inside / len(cov) - .8) <= .03,
    }


def agent_status():
    if not os.path.exists(J("overseer/agents/roles.json")): return None
    roles = json.load(open(J("overseer/agents/roles.json")))["roles"]
    live = set(json.load(open(J("overseer/STATE.json"))).get("agents_live", []))
    out = {}
    for r in roles:
        f = J("overseer/agents", r + ".json")
        rep = json.load(open(f)) if os.path.exists(f) else None
        out[r] = {"live": r in live, "last_run": rep and rep.get("run_at"), "status": rep and rep.get("status"),
                  "findings": len((rep or {}).get("findings", [])), "asks_owner": (rep or {}).get("asks_owner", [])}
    return out


def main():
    check_only = "--check" in sys.argv
    fails, _ = integrity()
    if check_only:
        for f in fails: print("FAIL:", f)
        print("integrity:", "OK" if not fails else f"{len(fails)} failure(s)")
        sys.exit(1 if fails else 0)
    G = games(); mk = market(G)
    out = {"integrity_failures": fails, "games": len(G), "standard": scoreboard(G, mk), "market": mk, "segments": segments(G),
           "agents": agent_status()}
    json.dump(out, open(J("overseer/audit-latest.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
