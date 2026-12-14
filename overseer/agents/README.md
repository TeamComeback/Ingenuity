# Agents that report to the Overseer

Six specialists, one Overseer. Each agent has one job, writes one report per run, and starts in **shadow**: its calls are logged and graded, and nothing acts on them until the Overseer promotes it on evidence (≥ 150 graded calls, recorded in `overseer/STATE.json` → `agents_live`). The pattern follows Perseverance's agent team.

```
                         OWNER  (approvals, HQ_HALT)
                           │
                       OVERSEER  (overseer/CHARTER.md: gate, ledger, weekly review; decides)
                           │
   ┌──────────┬──────────┬─┴────────┬──────────┬──────────┐
HISTORIAN   SCOUT      CLOSER     PROFESSOR   SKEPTIC    AUDITOR
patterns    inputs     market     outside     red team   scorekeeper
& history   & news     & CLV      research
```

| Agent | Job | First assignment |
|---|---|---|
| **Historian** | Multi-season archive; trends and patterns that hold across seasons | Verify a 2015–2025 closing-totals source; re-test September overs (I-020) |
| **Scout** | Current, correct inputs: lineups, starters, pen fatigue, injuries, weather, umpire | Automate the three manual refreshes (I-013); lineup-time re-projection (I-018) |
| **Closer** | Opening/closing totals and prices, CLV, line movement | Specify the capture pipeline (I-001) |
| **Professor** | Outside research turned into testable hypotheses | Literature review; five ranked hypotheses |
| **Skeptic** | Breaks every finding: lookahead, leaks, multiple testing, small samples | Audit `tools/theory_backtest.py`; write the leakage checklist |
| **Auditor** | Grades every agent and shadow idea; recommends promote / keep / bench | Define the scorecard |

Full mandates, inputs, outputs, cadence and how each is judged: `overseer/agents/roles.json`.

## How an idea travels
1. **An agent** files a finding with its evidence.
2. **The Skeptic** attacks it and files a hold or a clear.
3. **The Overseer** turns cleared ideas into a gate candidate (`overseer/candidates/`) and runs Stage 1.
4. Pass, and the owner says "Please Build" → **shadow** on live 2027 games, graded by **the Auditor**.
5. After ≥ 150 graded games with closes, **the Overseer** recommends promotion or rejection, and promotion is built on the owner's "Please Build". Engine changes wait for the engine hold to lift.

Evidence settles disagreements, never rank. The Overseer can overrule an agent only with numbers, and logs why.

## Rules every agent obeys
- **Before first pitch only.** Use only what was known before the game started. Final stats, end-of-season leaderboards, or closing lines used as inputs are lookahead.
- **Register before testing.** Write the hypothesis, side, subset and pass bar before looking. Report every test run, failures included.
- **Correct for the number of tests.** Report `q` (Benjamini-Hochberg) for every batch. Nothing with q ≥ 0.10 is a "finding"; it's a "lead".
- **Both halves.** An effect must hold in the earlier and the later half of its sample.
- **Reproducible or it didn't happen.** Cite the script and data file for every number. `save` refuses evidence that isn't in the repository.
- **Frozen data is never edited.** Freeze new data under a new dated name.
- **Paper only.** No agent places, sizes or recommends a real bet.
- **Stop** when `HQ_HALT` is `true` or `overseer/STATE.json` has `enabled: false`.
- **Nothing is built without the owner's "Please Build."** The one exception (owner, 2026-12-14): an agent files **its own report and nothing else** through a pull request (see *Filing a report* below). It never commits code, data, the ledger, the charter or another agent's report. Every proposed change goes in its report's `asks_owner` or as a finding with `proposes`, with its evidence and the files it would touch, for the Overseer to put under **"Ready to build — awaiting 'Please Build'"**.

## A run
```
python3 tools/agents.py brief <role>               # what you need: mandate, your ledger items, scoreboard, last reports
# ... do the work ...
python3 tools/agents.py save <role> report.json    # checks it and writes overseer/agents/<role>.json + history
# then file it: see "Filing a report" below
```

## Report format
```json
{
  "agent": "historian",
  "run_at": "2026-12-10T14:00:00-05:00",
  "status": "ok | degraded | blocked",
  "findings": [{
    "id": "H-001",
    "claim": "one sentence",
    "registered": "hypothesis, side, subset and pass bar, written before testing",
    "evidence": {"script": "repo path", "data": "repo path", "n": 0, "hit": 0.0, "roi": 0.0, "p": 0.0, "q": 0.0, "halves": [0.0, 0.0]},
    "verdict": "lead | finding | rejected | hold | clear | info",
    "proposes": "candidate name, or none"
  }],
  "issues": ["anything broken or stale"],
  "asks_owner": ["decisions only the owner can make"]
}
```
`lead`, `finding` and `rejected` are tested claims, so they need `registered` and evidence (script, data, n). A `finding` also needs q < 0.10 and both halves. `hold`/`clear` are the Skeptic's verdicts on others' work. `info` is for observations.

## Filing a report
The only thing an agent commits. Run from a fresh clone of `main`:
```
git checkout -b agent-<role>-YYYY-MM-DD
python3 tools/agents.py save <role> report.json
python3 tools/agents.py scope agent-<role>-YYYY-MM-DD origin/main   # must print "scope: OK"
git add overseer/agents/<role>.json overseer/agents/history/<role>/
git commit -m "<Role> report YYYY-MM-DD"
git push -u origin agent-<role>-YYYY-MM-DD
gh api repos/TeamComeback/ingenuity/pulls -f title="<Role> report YYYY-MM-DD" -f head=agent-<role>-YYYY-MM-DD -f base=main -f body="Agent report only."
```
Then wait for the `Overseer check` on the pull request's head commit (`gh api repos/TeamComeback/ingenuity/commits/<sha>/check-runs`, up to 10 minutes). Merge with `gh api -X PUT repos/TeamComeback/ingenuity/pulls/<n>/merge -f merge_method=squash` **only** if it concluded `success`. If it failed, leave the pull request open and say why in your summary; never change anything else to make it pass. The check fails any `agent-` branch that touches a file outside `overseer/agents/<role>.json` and `overseer/agents/history/<role>/`.
