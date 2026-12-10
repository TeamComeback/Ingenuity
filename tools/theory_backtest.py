"""Theory backtest: 21 pre-registered market theories against the 2026 totals (first run 2026-12-10).

Usage:
  python3 tools/theory_backtest.py            # prints the table, rewrites data/season-2026/backtest-theories.json
  python3 tools/theory_backtest.py --json     # prints the result JSON only (the Overseer check compares it)
  python3 tools/theory_backtest.py --fetch    # re-download MLB context to data/season-2026/game-context.json
                                              # (frozen: only ever into a NEW dated file, never over the old one)

Reads only frozen files, so every run gives the same answer:
  data/season-2026/game-snapshots.json   lines, prices, weather and model inputs (Ingenuity app)
  data/season-2026/game-context.json     day/night, series, doubleheaders, plate umpire, travel, official runs (MLB Stats API)

Each theory is a subset of games and a side (over/under), written BEFORE looking at results. A new theory is
added at the end of the list and the whole batch is re-corrected; no theory is removed after it fails.
"""
import json, math, os, re, statistics as st, sys, collections
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: os.path.join(ROOT, p)
log = (lambda *a: None) if "--json" in sys.argv else print

if "--fetch" in sys.argv:
    raise SystemExit("Fetch into a new dated file with the Historian's tooling; game-context.json is frozen.")

n = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z ]", "", (s or "").lower())).strip()
SN = json.load(open(J('data/season-2026/game-snapshots.json'), encoding='utf-8'))['games_list']
CX = json.load(open(J('data/season-2026/game-context.json'), encoding='utf-8'))['games_list']
cx_by = collections.defaultdict(list)
for r in CX: cx_by[f"{r['date']}|{n(r['away'])}@{n(r['home'])}"].append(r)
snap_by = collections.defaultdict(list)
for g in SN: snap_by[g['key']].append(g)
M = []
for k, gs in snap_by.items():
    cs = sorted(cx_by.get(k, []), key=lambda r: r['start'] or '')
    gs = sorted(gs, key=lambda g: g.get('start') or '')
    if not cs: continue
    for g, c in zip(gs, cs):
        if g['final'] is None: continue
        line = (g['close'] or {}).get('line', (g['last'] or {}).get('line'))
        if line is None: continue
        src = g['close'] or g['last']
        try: line = float(line)
        except (TypeError, ValueError): continue
        M.append({**g, "cx": c, "L": line, "app_final": g['final'], "Lsrc": "close" if g['close'] else "last",
                  "po": src.get('over'), "pu": src.get('under'), "runs": c['runs']})
        M[-1]['final'] = c['runs']   # MLB's official total is the truth
M.sort(key=lambda g: (g['date'], g['cx']['start'] or ''))
bad = sum(g['app_final'] != g['runs'] for g in M)
log(f"market games {len(M)} ({sum(g['Lsrc']=='close' for g in M)} with close) {M[0]['date']}..{M[-1]['date']}; final mismatch vs MLB {bad}")

def dec(a):
    if a is None: return 1.909
    return 1 + (a / 100 if a > 0 else 100 / -a)

def evaluate(name, picks, hyp):
    """picks: list of (game, side) side in {'O','U'}"""
    res = []
    for g, s in picks:
        if g['final'] == g['L']: continue
        win = (g['final'] > g['L']) == (s == 'O')
        d = dec(g['po'] if s == 'O' else g['pu'])
        res.append((g, win, (d - 1) if win else -1.0))
    k = len(res); w = sum(r[1] for r in res)
    if k == 0: return {"test": name, "n": 0}
    # exact two-sided binomial p vs 0.5
    def binp(w, k):
        pmf = [math.comb(k, i) * 0.5 ** k for i in range(k + 1)]
        obs = pmf[w]; return min(1.0, sum(p for p in pmf if p <= obs + 1e-15))
    roi = sum(r[2] for r in res) / k
    half = sorted(res, key=lambda r: r[0]['date']); h = k // 2
    hr = lambda xs: sum(x[1] for x in xs) / len(xs) if xs else None
    return {"test": name, "hyp": hyp, "n": k, "hit": round(w / k, 3), "roi": round(roi, 3), "p": round(binp(w, k), 4),
            "first_half": round(hr(half[:h]), 3) if h else None, "second_half": round(hr(half[h:]), 3) if k - h else None}

T = []
ALL = M
cl = lambda g: float((g['close'] or {}).get('line'))
op = lambda g: None if (g['open'] or {}).get('line') is None else float(g['open']['line'])
sn = lambda g: (g['proj'] or {}).get('snap') or {}
wx = lambda g: g.get('wx') or {}
T.append(evaluate("T01 overs, every game", [(g, 'O') for g in ALL], "2026 totals ran over the market"))
T.append(evaluate("T02 under on totals 9.5+", [(g, 'U') for g in ALL if g['L'] >= 9.5], "public over money inflates high totals"))
T.append(evaluate("T03 over on totals 7.5 or less", [(g, 'O') for g in ALL if g['L'] <= 7.5], "pitchers' duels get shaded too low"))
mv = [g for g in ALL if g['close'] and op(g) is not None and op(g) != cl(g)]
T.append(evaluate("T04 follow the move (open to close)", [(g, 'O' if cl(g) > op(g) else 'U') for g in mv], "late money is sharp"))
T.append(evaluate("T05 fade the move", [(g, 'U' if cl(g) > op(g) else 'O') for g in mv], "moves overshoot"))
T.append(evaluate("T06 over when 85F+", [(g, 'O') for g in ALL if (wx(g).get('temp') or 0) >= 85 and not wx(g).get('roof')], "heat carries the ball; market underprices it"))
T.append(evaluate("T07 over, wind out 5+ mph", [(g, 'O') for g in ALL if (wx(g).get('windOut') or 0) >= 5 and not wx(g).get('roof')], "market underprices wind out"))
T.append(evaluate("T08 under, wind in 5+ mph", [(g, 'U') for g in ALL if (wx(g).get('windOut') or 0) <= -5 and not wx(g).get('roof')], "market underprices wind in"))
def day_after_night(g):
    c = g['cx']
    return c['dn'] == 'day' and any((c[s + '_prev'] or {}).get('dn') == 'night' and (c[s + '_prev'] or {}).get('gap') == 1 for s in ('away', 'home'))
T.append(evaluate("T09 under, day game after a night game", [(g, 'U') for g in ALL if day_after_night(g)], "tired hitters"))
T.append(evaluate("T10 under, getaway day (series finale in daytime)", [(g, 'U') for g in ALL if g['cx']['sgn'] and g['cx']['sgn'] == g['cx']['gis'] and g['cx']['dn'] == 'day'], "getaway-day lineups and focus"))
T.append(evaluate("T11 over, game 2 of a doubleheader", [(g, 'O') for g in ALL if g['cx']['dh'] in ('Y', 'S') and g['cx']['gnum'] == 2], "taxed bullpens and backup lineups"))
def traveled(g, s):
    p = g['cx'][s + '_prev']; return bool(p) and p['gap'] == 1 and p['venue'] != g['cx']['venue']
T.append(evaluate("T12 under, away team traveled overnight", [(g, 'U') for g in ALL if traveled(g, 'away')], "travel fatigue"))
T.append(evaluate("T13 over, series opener", [(g, 'O') for g in ALL if g['cx']['sgn'] == 1], "fresh matchups favour hitters"))
T.append(evaluate("T14 over, both pens fatigued (model input)", [(g, 'O') for g in ALL if sn(g).get('aFat') is not None and sn(g)['aFat'] + sn(g)['hFat'] >= 1.0], "tired bullpens leak runs late"))
v27 = [g for g in ALL if g['proj'] and g['proj'].get('eng') == '2.7' and g['proj'].get('model') is not None]
T.append(evaluate("T15 v2.7 side when 1+ run off the line", [(g, 'O' if g['proj']['model'] > g['L'] else 'U') for g in v27 if abs(g['proj']['model'] - g['L']) >= 1], "big model disagreements"))
agree = [g for g in v27 if g in mv and (g['proj']['model'] > op(g)) == (cl(g) > op(g))]
T.append(evaluate("T16 v2.7 side when the line moved its way", [(g, 'O' if g['proj']['model'] > g['L'] else 'U') for g in agree], "model plus market confirmation"))
def juiced(g):
    po, pu = g['po'], g['pu']
    if po is None or pu is None: return None
    return 'O' if dec(po) < dec(pu) - 0.04 else 'U' if dec(pu) < dec(po) - 0.04 else None
T.append(evaluate("T17 side the price leans to (juiced side)", [(g, juiced(g)) for g in ALL if juiced(g)], "price shading reveals sharp side"))
T.append(evaluate("T18 under in September", [(g, 'U') for g in ALL if g['date'] >= '2026-09-01'], "late-season lineups and cooler nights"))
# walk-forward umpire: HP umpire's mean runs in his EARLIER 2026 games (full season from MLB), vs league mean so far
CXs = sorted(CX, key=lambda r: (r['date'], r['start'] or ''))
ump_hist = collections.defaultdict(list); lg = []
ump_pre = {}
for r in CXs:
    h = ump_hist.get(r['hp'], [])
    if len(h) >= 12 and lg:
        ump_pre[r['pk']] = st.mean(h) - st.mean(lg)
    ump_hist[r['hp']].append(r['runs']); lg.append(r['runs'])
up = [(g, 'O' if ump_pre[g['cx']['pk']] > 0 else 'U') for g in ALL if abs(ump_pre.get(g['cx']['pk'], 0)) >= 0.75]
T.append(evaluate("T19 umpire lean (his earlier 2026 games +/-0.75 runs)", up, "plate umpires have zones the market underprices"))
# walk-forward team over trend: both teams' over record vs line in their last 10 lined games
hist = collections.defaultdict(list); tp = []
for g in ALL:
    a, h_ = g['away'], g['home']
    ra, rh = hist[a][-10:], hist[h_][-10:]
    if len(ra) == 10 and len(rh) == 10:
        s = sum(ra) + sum(rh)
        if s >= 13: tp.append((g, 'O'))
        elif s <= 7: tp.append((g, 'U'))
    if g['final'] != g['L']:
        o = int(g['final'] > g['L']); hist[a].append(o); hist[h_].append(o)
T.append(evaluate("T20 ride hot over/under teams (last 10, both teams)", tp, "trends persist"))
T.append(evaluate("T21 fade hot over/under teams", [(g, 'U' if s == 'O' else 'O') for g, s in tp], "trends revert"))
T.append(evaluate("T22 under on Sundays", [(g, 'U') for g in ALL if date.fromisoformat(g['date']).weekday() == 6], "Sunday day games, rested regulars"))

# Benjamini-Hochberg across all tests
T = [t for t in T if t.get('n')]
ps = sorted(range(len(T)), key=lambda i: T[i]['p']); m = len(T)
q = [None] * m; prev = 1.0
for rank in range(m, 0, -1):
    i = ps[rank - 1]; prev = min(prev, T[i]['p'] * m / rank); q[i] = round(prev, 3)
for t, qq in zip(T, q): t['q'] = qq
out = {"games": len(M), "with_close": sum(g['Lsrc'] == 'close' for g in M), "first": M[0]['date'], "last": M[-1]['date'],
       "method": "pushes excluded; ROI flat stake at the recorded price; p exact two-sided binomial vs 0.5; q Benjamini-Hochberg across all tests",
       "verdict": "no test survives correction (all q >= 0.10)" if all(t['q'] >= 0.10 for t in T) else "at least one test has q < 0.10: send to the Skeptic",
       "tests": T}
if "--json" in sys.argv:
    print(json.dumps(out, indent=1))
else:
    json.dump(out, open(J("data/season-2026/backtest-theories.json"), "w"), indent=1)
    print(f"{'test':<56}{'n':>5}{'hit':>7}{'ROI':>8}{'p':>8}{'q':>7}  halves")
    for t in T:
        print(f"{t['test']:<56}{t['n']:>5}{t['hit']:>7.3f}{t['roi']:>+8.3f}{t['p']:>8.3f}{t['q']:>7.3f}  {t['first_half']}/{t['second_half']}")
    print(out["verdict"])
