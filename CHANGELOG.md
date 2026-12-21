# Changelog

Every change is entered here: date, agent, what changed, why, and how to undo it (The Standard, Art. III).

## 2026-12-14 — I-001 phase 1: v2.7 runs headless from the unchanged app (Overseer, owner: "Please Build")
- **What:** adds `tools/headless_run.js`. It loads the inline script of `index.html` into a Node sandbox with inert browser stubs and no network, and calls the app's own functions: the seed rosters, the same import path the auto-refresh uses for `data/stats/*.csv`, the board's slate pricer and the v2.7 engine. Commands: `selftest`, `teams`, `slate <games.json>`, `replay`. The `Overseer check` now runs `node tools/headless_run.js selftest`, so a change to `index.html` that breaks headless pricing fails the check. Ledger I-001 moves to in-progress.
- **Evidence:** selftest passes (engine 2.7, 30 teams, all 5 stats files import). Snapshot replay, 489 v2.7 games: mean gap −0.04 runs, mean absolute gap 0.34.
- **Not yet trusted:** the 13-game slate of 2026-09-20, priced from `data/stats`, came out about 0.56 runs below the app's numbers that day. The device's team database and any Brain overrides differ from `data/stats`. Phase 2 finds that gap before any daily workflow is added. No workflow, schedule or odds call is added here.
- **Engine:** untouched (v2.7). `index.html` is not modified.
- **Undo:** revert this pull request.

## 2026-12-14 — Agents run and file their own reports (Overseer, owner: "Please Build")
- **What:** agents may now commit one thing: their own report (`overseer/agents/<role>.json` and its history), through a pull request that merges only when the `Overseer check` passes. A new check step (`python3 tools/agents.py scope`) fails any `agent-` pull request that touches another file. The procedure is in `overseer/agents/README.md` ("Filing a report"). `overseer/CHARTER.md` section 2 and step 3, `overseer/STATE.json` → `authority`, and the README record the exception. Weekly offseason scheduled tasks run the agents on Sundays, before the Monday review: the Historian and Professor tasks were created on 2026-12-14; the Closer, Skeptic and Auditor tasks still need the owner's approval to be created. The Scout stays off until spring training.
- **Why:** no agent had ever run, and the old rule sent reports to the owner's project, where the Overseer's scheduled review cannot read them.
- **Unchanged:** the Overseer itself still commits nothing. The ledger, charter, data and code stay proposals.
- **Engine:** untouched (v2.7). The app is not modified.
- **Undo:** revert this pull request and delete the "Ingenuity agent" scheduled tasks.

## 2026-12-14 — Ledger: two rejected ideas and a wording fix (Overseer, owner: "Please Build")
- **What:** adds `overseer/candidates/umpire_env.py` and `overseer/candidates/fatigue_weight.py` with their gate results in `overseer/results/`, ledger items I-023 and I-024 (both rejected), notes on I-002 and I-020, the I-021 title fix (22 tests, not 21), and the review `overseer/reports/2026-12-14.md`.
- **Why:** a rejected idea is a result worth keeping. Both were pre-registered before running.
- **Evidence:** umpire offset MAE 3.4585 → 3.4756, P(better) 0.036; fatigue re-weight MAE 3.4585 → 3.4669, P(better) 0.288 (`python3 tools/gate.py --all`).
- **Engine:** untouched (v2.7). The app is not modified.
- **Undo:** revert this pull request.

## 2026-12-10 — "Please Build" rule written into the repo (Claude, owner: "Please Build", issue #11)
- **What:** the Overseer and its agents are research-only. `overseer/CHARTER.md` section 2 (Authority) and review steps 2–4 and 7–11 now say to propose, not build. Rollback after an engine promotion is proposed as urgent, not applied. `overseer/STATE.json` → `authority` records the change. `overseer/agents/README.md` drops the rule that let agents merge their own reports. `tools/agents.py save` says not to commit. The README states the rule.
- **Why:** the owner's rule, "nothing is built in the model until I say Please Build," replaces the full autonomy granted earlier the same day.
- **Engine:** untouched (v2.7). The app is not modified.
- **Undo:** revert this pull request.

## 2026-12-10 — Agent framework and theory backtest (Claude, owner: "Please Build")
- **What:** six agents now report to the Overseer: Historian, Scout, Closer, Professor, Skeptic and Auditor. `overseer/agents/roles.json` holds the registry, `overseer/agents/README.md` the framework, and `tools/agents.py` the brief, save, list and check commands. Every agent starts in shadow (`agents_live` is empty in `overseer/STATE.json`). The Overseer check now validates every filed agent report. The charter's review step 3 reads the agents first. Adds `tools/theory_backtest.py`, with frozen MLB game context in `data/season-2026/game-context.json` and results in `data/season-2026/backtest-theories.json`.
- **Result:** 21 public betting angles on 872 games of 2026 totals. None survives correction for multiple tests. Leads: v2.7 when 1+ run off the line (59.1%, n 110; ledger I-002) and September overs (57.3%, n 328; I-020). Ledger now holds 22 items.
- **Engine:** untouched (v2.7). The app is not modified.
- **Undo:** revert this pull request.

## 2026-12-10 — Betting history made private (Claude, at the owner's direction)
- **What:** removes the personal betting history (`BET_HISTORY`, 2,695 rows), the seed bets, and personal dollar figures in notes from `index.html`. The app now reads the history from the device's own storage before the first render, and never overwrites that copy with an empty list. With no history stored, the History tab says so instead of failing.
- **Why:** the repository is public. The owner keeps the history private and uses it for analysis. The private copy lives in the owner's claude.ai project, not in this repo.
- **Tested** in Chromium: a fresh device renders with no errors; the owner's current device keeps its profile (2,638 settled bets); after restoring the private file the profile matches the old build exactly.
- **Engine:** untouched (v2.7).
- **Undo:** revert this pull request.

## 2026-12-10 — Overseer established (Claude, at the owner's direction)
- **What:** adds the Ingenuity Overseer: `overseer/CHARTER.md` (standing orders), `overseer/STATE.json` (on/off switch, engine hold, frozen-file hashes), `overseer/ledger.json` (17 ideas with verdicts), the promotion gate `tools/gate.py` with six candidates in `overseer/candidates/`, the audit `tools/overseer_audit.py`, and the `Overseer check` workflow on every pull request. Freezes `data/season-2026/game-snapshots.json` (941 games, 315 closing lines, no stakes) from the 2026-10-13 app backup.
- **Authority:** the owner granted the Overseer full autonomy on 2026-12-10. It merges its own pull requests once CI passes. Engine changes still need the two-stage gate and stay on hold until the 2027 season is confirmed.
- **Corrections:** (1) "0 closing lines captured" was wrong. 315 were captured from Aug 13, 276 of them in the regular season on v2.7. (2) PR #5 cited `graded-intervals.json` and `backtest_intervals.py`, neither of which was committed. The script is rebuilt on committed data (80.1% coverage on 487 games, same verdict) and `backtest-intervals.json` is regenerated.
- **Engine:** untouched. `index.html` is not modified.
- **Undo:** revert this pull request. To pause without reverting, set `enabled: false` in `overseer/STATE.json`.
## 2026-11-28 — HQ halt check (Claude, at the owner's direction)
- **What:** every workflow job now starts with `if: vars.HQ_HALT != 'true'`. While the repository (or organisation) variable `HQ_HALT` is `true`, all runs are skipped cleanly (shown as skipped, not failed).
- **Why:** The Standard, Article I, the single global stop. Skipping rather than failing avoids tripping the three-consecutive-failures trigger.
- **Undo:** revert this pull request. To halt: set `HQ_HALT` to `true` under Settings → Secrets and variables → Actions → Variables. To resume: delete it or set it to anything else.
