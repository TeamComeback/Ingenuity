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
- **Nothing is built without the owner's "Please Build."** No agent commits, pushes, opens pull requests or merges, its own reports included. Reports go to the owner's project. Every proposed change goes in a **"Ready to build — awaiting 'Please Build'"** section with its evidence and the files it would touch.

## A run
```
python3 tools/agents.py brief <role>               # what you need: mandate, your ledger items, scoreboard, last reports
# ... do the work ...
python3 tools/agents.py save <role> report.json    # checks it locally; do not commit the result
# write the report to the owner's project, with a "Ready to build — awaiting 'Please Build'" section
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
