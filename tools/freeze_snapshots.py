"""Freeze per-game projection snapshots from an Ingenuity app backup.

Usage: python3 -I tools/freeze_snapshots.py BACKUP.json data/season-2026/game-snapshots.json

Keeps, per game: teams, starters, start time, the opening / last-seen / closing
total and prices, weather, the model's projection with its input snapshot, and
the final score. Drops everything about stakes, bets and the bet ledger, so the
file is safe in a public repository. Read-only once committed: never edit it,
re-freeze from a newer backup instead.
"""
import json, re, sys
from datetime import date

src, dst = sys.argv[1], sys.argv[2]
backup = json.load(open(src, encoding="utf-8"))
data = backup["data"]
archive = data["ingenuity:slate:archive"]


def key(day, away, home):
    n = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z ]", "", s.lower())).strip()
    return f"{day}|{n(away)}@{n(home)}"


def pick(d, *names):
    return {n: d.get(n) for n in names if d.get(n) is not None} if d else None


games = []
for day in sorted(archive):
    for g in archive[day]["games"]:
        p = g.get("proj") or None
        games.append({
            "key": key(day, g["away"], g["home"]),
            "date": day, "away": g["away"], "home": g["home"],
            "awayP": g.get("awayP"), "homeP": g.get("homeP"), "start": g.get("start"),
            "open": pick({"line": g.get("openLine"), "over": g.get("openOver"), "under": g.get("openUnder"), "ts": g.get("openTs")}, "line", "over", "under", "ts") or None,
            "last": pick(g, "line", "over", "under") | ({"ts": g["lastTs"]} if g.get("lastTs") else {}),
            "close": ({"line": g["closeLine"], "over": g.get("closeOver"), "under": g.get("closeUnder"),
                       "at": g.get("closeAt"), "minsOut": g.get("closeMinsOut"), "eng": g.get("closeEng")}
                      if g.get("closeLine") is not None else None),
            "wx": g.get("wx"),
            "proj": ({"model": p.get("model"), "pOver": p.get("pOver"), "atLine": p.get("atLine"), "edge": p.get("edge"),
                      "day": p.get("day"), "ts": p.get("ts"), "how": p.get("how"),
                      "eng": (p.get("snap") or {}).get("eng"), "snap": p.get("snap")} if p else None),
            "skip": g.get("skip"),
            "final": g.get("final"),
        })

out = {
    "frozen": date.today().isoformat(),
    "source": f"Ingenuity app backup exported {backup.get('exported', '?')[:10]} (slate archive only; no stakes, bets or ledger)",
    "read_only": True,
    "first_date": games[0]["date"], "last_date": games[-1]["date"],
    "games": len(games),
    "with_projection": sum(g["proj"] is not None for g in games),
    "with_snapshot": sum(bool(g["proj"] and g["proj"]["snap"]) for g in games),
    "with_final": sum(g["final"] is not None for g in games),
    "closing_lines_captured": sum(g["close"] is not None for g in games),
    "notes": [
        "close = the last total and prices seen before first pitch; minsOut = minutes before first pitch it was read (all <= 90).",
        "proj.day/ts = when the projection was last run, Eastern clock as shown in the app.",
        "final = total runs. Postseason games after Sep 27 are included; filter by date for regular season.",
    ],
    "games_list": games,
}
json.dump(out, open(dst, "w", encoding="utf-8"), indent=0, ensure_ascii=False, separators=(",", ":"))
print({k: v for k, v in out.items() if k != "games_list"})
