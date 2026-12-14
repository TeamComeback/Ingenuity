# Ingenuity

MLB run-totals Monte Carlo research app. Single page: `index.html`.

## Automatic stats

Stats no longer need to be pasted by hand.

- **`tools/fetch_stats.py`** pulls season batting, 14-day form, pitchers, player
  platoon splits, team xwOBA, team OAA and catcher framing from Baseball Savant
  and the MLB Stats API. Every player is routed to his **current** club by MLB
  player id, read from each club's 40-man roster. Standard library only.
- **`.github/workflows/stats.yml`** runs it every morning and commits the result
  to `data/stats/` — only when the numbers actually changed.
- In the app: **Database → Import → Check for new stats.** Each file goes through
  the same preview a paste does. Nothing changes until you tap **Apply**.

Safeguards:

- If any source is down or returns thin data, the run fails and publishes
  nothing, so a half-refreshed set never reaches the app.
- Before opening day the run exits quietly and keeps last season's files.
- Every refresh is a commit, so the history of what the model was fed is kept
  and any refresh can be reverted.

Run it manually: **Actions → Refresh stats → Run workflow** (optionally with a
season), or locally with `python3 tools/fetch_stats.py`.

No API keys are used or stored. This repository is public; never commit keys.

## 2026 offseason backtest (frozen Nov 9, 2026)
`data/season-2026/graded-games.json` is the read-only 2026 graded-games snapshot (701 graded, 489 on v2.7). `python3 tools/backtest_calibration.py data/season-2026/graded-games.json` compares baseline v2.7 with a CALIBRATION_OFFSET correction. Result (`backtest-calibration.json`): **rejected**. The offset removes the +0.23 bias, but totals error and O/U hit rate get slightly worse, and the bias is within noise. 0 closing lines were captured, so closing-line value can't be measured yet.

`python3 tools/backtest_intervals.py data/season-2026/game-snapshots.json` tests whether a narrower 80% band ("v2.7-narrow", rescaled around the model total; v2.7 untouched) would sit closer to target. Result (`data/season-2026/backtest-intervals.json`): **not needed**. v2.7's band covers **80.1%** of its 487 games (mean width 9.9 runs). A rescale fit on games before 2026-09-15 came out wider (1.2x), and v2.7 covered 85.6% of the later games, so the gap is noise. *The first version of this test (PR #5) read a file that was never committed; the Overseer rebuilt it on committed data on 2026-12-10 with the same verdict.*

## Headless v2.7 (I-001, phase 1)

`node tools/headless_run.js selftest` runs the app's own engine and slate pricer in Node, straight from the unchanged `index.html`, with no network. `teams` builds the team database from the seed rosters and `data/stats/`; `slate <games.json>` prices a slate; `replay` re-prices the frozen 2026 snapshots as a sanity check. It is not yet trusted for daily use: full-slate parity with the app is still open (ledger I-001).

## The Overseer

An agent that reviews Ingenuity every week (daily in season), working to the standing orders in `overseer/CHARTER.md`. **Owner rule (2026-12-10): nothing is built until the owner says "Please Build."** The Overseer and its agents research, test and propose. They don't commit or merge, with one exception (owner, 2026-12-14): each agent files its own weekly report, and only that, through a pull request that the `Overseer check` confines to its report files.

- **Scoreboard:** does v2.7 know anything the closing total doesn't? `python3 tools/overseer_audit.py`
- **Gate:** every idea becomes a file in `overseer/candidates/` and must pass `python3 tools/gate.py --all` on the 2026 replay, then in shadow on live 2027 games, before it reaches the engine. Results are in `overseer/results/`.
- **Ledger:** every idea and its verdict, with the evidence, is in `overseer/ledger.json`. Reviews go in `overseer/reports/`.
- **Enforcement:** the `Overseer check` workflow fails any pull request that cites a missing file, claims a result that doesn't reproduce, edits frozen data, or contains a secret.
- **Agents:** six specialists report to it (Historian, Scout, Closer, Professor, Skeptic, Auditor), all in shadow until promoted on evidence. See `overseer/agents/README.md`; run `python3 tools/agents.py list`.
- **Theory backtest:** `python3 tools/theory_backtest.py` tests 21 public betting angles on 872 games of 2026 totals. None survives correction for multiple tests (`data/season-2026/backtest-theories.json`). Game context is frozen in `data/season-2026/game-context.json`.
- **Stop it:** set `enabled` to `false` in `overseer/STATE.json`, or set the `HQ_HALT` Actions variable to `true`.

`data/season-2026/game-snapshots.json` is the frozen per-game record: inputs, weather, opening, last-seen and closing totals and prices, projections, finals. It has no stakes. It includes **315 closing lines** captured 1–90 minutes before first pitch.
