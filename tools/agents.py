"""The agents that report to the Overseer: briefs in, reports out, every report checked.

  python3 tools/agents.py list                      who they are, status, last report
  python3 tools/agents.py brief <role>              everything that agent needs for a run, as JSON
  python3 tools/agents.py save <role> <file.json>   check a report and file it (overseer/agents/<role>.json + history)
  python3 tools/agents.py check                     check every filed report (run by the Overseer check on every PR)
  python3 tools/agents.py scope <branch> <base>     an agent-<role>-... branch may touch only that role's report files

Roles and mandates live in overseer/agents/roles.json; the full framework in overseer/agents/README.md.
Every agent starts in shadow: its calls are logged and graded, nothing acts on them, until the Overseer
promotes it on evidence (overseer/STATE.json -> agents_live).
"""
import json, os, re, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
ROLES = json.load(open(J("overseer/agents/roles.json")))["roles"]
STATUSES = {"ok", "degraded", "blocked"}
VERDICTS = {"lead", "finding", "rejected", "hold", "clear", "info"}
SECRET = re.compile(r"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|apiKey=[0-9a-f]{24,})")


def load(path):
    return json.load(open(path, encoding="utf-8"))


def validate(role, rep):
    """Return a list of problems; empty means the report may be filed."""
    p = []
    if role not in ROLES:
        return [f"unknown role '{role}' (known: {', '.join(ROLES)})"]
    if rep.get("agent") != role:
        p.append(f"'agent' must be '{role}'")
    try:
        datetime.fromisoformat(str(rep.get("run_at", "")).replace("Z", "+00:00"))
    except ValueError:
        p.append("'run_at' must be an ISO date-time")
    if rep.get("status") not in STATUSES:
        p.append(f"'status' must be one of {sorted(STATUSES)}")
    ids = set()
    for i, f in enumerate(rep.get("findings", [])):
        where = f"findings[{i}]"
        for k in ("id", "claim", "verdict"):
            if not f.get(k):
                p.append(f"{where}: '{k}' is required")
        if f.get("id") in ids:
            p.append(f"{where}: duplicate id {f.get('id')}")
        ids.add(f.get("id"))
        if f.get("verdict") and f["verdict"] not in VERDICTS:
            p.append(f"{where}: verdict must be one of {sorted(VERDICTS)}")
        ev = f.get("evidence") or {}
        if f.get("verdict") in ("lead", "finding", "rejected"):
            if not f.get("registered"):
                p.append(f"{where}: a tested claim needs 'registered' (hypothesis, side, subset, pass bar written before testing)")
            for k in ("script", "data", "n"):
                if ev.get(k) in (None, ""):
                    p.append(f"{where}: evidence.{k} is required for a tested claim")
        for k in ("script", "data"):
            v = ev.get(k)
            if v and not str(v).startswith(("http://", "https://", "project:")) and not os.path.exists(J(v)):
                p.append(f"{where}: evidence.{k} '{v}' is not in the repository (reproducible or it didn't happen)")
        if f.get("verdict") == "finding":
            q, halves = ev.get("q"), ev.get("halves")
            if q is None or q >= 0.10:
                p.append(f"{where}: a 'finding' needs q < 0.10 after correcting for every test run; call it a 'lead' otherwise")
            if not (isinstance(halves, list) and len(halves) == 2 and all(h is not None for h in halves)):
                p.append(f"{where}: a 'finding' needs evidence.halves [earlier, later]")
    for k in ("issues", "asks_owner"):
        if k in rep and not isinstance(rep[k], list):
            p.append(f"'{k}' must be a list")
    if SECRET.search(json.dumps(rep)):
        p.append("report contains a secret-shaped string")
    return p


def last_report(role):
    path = J("overseer/agents", f"{role}.json")
    return load(path) if os.path.exists(path) else None


def cmd_list():
    live = set(load(J("overseer/STATE.json")).get("agents_live", []))
    for role, r in ROLES.items():
        rep = last_report(role)
        last = f"{rep['run_at'][:16]} {rep['status']}, {len(rep.get('findings', []))} findings" if rep else "no report yet"
        print(f"{r['name']:<10} {'LIVE' if role in live else 'shadow':<7} {last}")


def cmd_brief(role):
    if role not in ROLES:
        raise SystemExit(f"unknown role '{role}' (known: {', '.join(ROLES)})")
    state = load(J("overseer/STATE.json"))
    ledger = load(J("overseer/ledger.json"))["ideas"]
    audit = load(J("overseer/audit-latest.json")) if os.path.exists(J("overseer/audit-latest.json")) else {}
    reports = sorted(os.listdir(J("overseer/reports")))
    print(json.dumps({
        "role": role, **ROLES[role],
        "live": role in state.get("agents_live", []),
        "rules": "overseer/agents/README.md#rules-every-agent-obeys",
        "engine_hold": state.get("engine_hold"),
        "your_ledger_items": [i for i in ledger if role in (i.get("agents") or [])],
        "open_ledger_items": [{"id": i["id"], "title": i["title"], "status": i["status"]} for i in ledger
                              if i["status"] in ("accepted", "in-progress", "parked", "shadow")],
        "scoreboard": {"standard": audit.get("standard"), "market": {k: v for k, v in (audit.get("market") or {}).items() if k != "ou_vs_close_by_gap"}},
        "your_last_report": last_report(role),
        "other_agents_last_reports": {r: (last_report(r) or {}).get("run_at") for r in ROLES if r != role},
        "latest_overseer_review": f"overseer/reports/{reports[-1]}" if reports else None,
        "report_schema": "overseer/agents/README.md#report-format",
        "save_with": f"python3 tools/agents.py save {role} <your-report.json>",
    }, indent=1, ensure_ascii=False))


def cmd_save(role, path):
    rep = load(path)
    probs = validate(role, rep)
    if probs:
        print("NOT FILED:", *probs, sep="\n  - ")
        sys.exit(1)
    os.makedirs(J("overseer/agents/history", role), exist_ok=True)
    stamp = rep["run_at"][:19].replace(":", "").replace("-", "")
    for dest in (J("overseer/agents", f"{role}.json"), J("overseer/agents/history", role, f"{stamp}.json")):
        json.dump(rep, open(dest, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"filed overseer/agents/{role}.json and history/{role}/{stamp}.json "
          f"({len(rep.get('findings', []))} findings, status {rep['status']}). File it through a pull request that touches only your report (overseer/agents/README.md, 'Filing a report').")


def check():
    """Problems in filed reports, for the Overseer check."""
    fails = []
    for role in ROLES:
        files = []
        if os.path.exists(J("overseer/agents", f"{role}.json")):
            files.append(J("overseer/agents", f"{role}.json"))
        hist = J("overseer/agents/history", role)
        if os.path.isdir(hist):
            files += [os.path.join(hist, f) for f in sorted(os.listdir(hist)) if f.endswith(".json")]
        for f in files:
            try:
                for pr in validate(role, load(f)):
                    fails.append(f"{os.path.relpath(f, ROOT)}: {pr}")
            except Exception as e:
                fails.append(f"{os.path.relpath(f, ROOT)}: unreadable ({e})")
    for f in os.listdir(J("overseer/agents")):
        if f.endswith(".json") and f != "roles.json" and f[:-5] not in ROLES:
            fails.append(f"overseer/agents/{f}: not a known role")
    return fails


def scope(branch, base):
    """Problems if an agent branch touches anything but its own report files."""
    m = re.match(r"agent-([a-z]+)-", branch)
    if not m or m.group(1) not in ROLES:
        return [f"branch '{branch}' must be named agent-<role>-YYYY-MM-DD with a known role"]
    role = m.group(1)
    import subprocess
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode:
        return [f"git diff against {base} failed: {out.stderr.strip()[-200:]}"]
    allowed = lambda f: f == f"overseer/agents/{role}.json" or f.startswith(f"overseer/agents/history/{role}/")
    files = [f for f in out.stdout.split() if f]
    if not files:
        return ["the branch changes nothing"]
    return [f"agent branch for '{role}' touches {f}; agents file only their own report" for f in files if not allowed(f)]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["list"]:
        cmd_list()
    elif a[:1] == ["brief"] and len(a) == 2:
        cmd_brief(a[1])
    elif a[:1] == ["save"] and len(a) == 3:
        cmd_save(a[1], a[2])
    elif a[:1] == ["scope"] and len(a) == 3:
        f = scope(a[1], a[2])
        print(*(["FAIL: " + x for x in f] or ["scope: OK"]), sep="\n")
        sys.exit(1 if f else 0)
    elif a[:1] == ["check"]:
        f = check()
        print(*(["FAIL: " + x for x in f] or ["agent reports: OK"]), sep="\n")
        sys.exit(1 if f else 0)
    else:
        raise SystemExit(__doc__)
