#!/usr/bin/env node
// Headless v2.7: runs Ingenuity's own engine and slate pricer outside the browser.
//
// I-001 phase 1 (owner: "Please Build", 2026-12-14). Nothing here re-implements the model.
// The inline script of index.html is loaded, unchanged, into a Node sandbox with inert
// browser stubs, and the app's own functions are called: mergeSeedRosters (seed teams),
// planImport (the same import path the app's auto-refresh uses for data/stats/*.csv),
// projectSlate (the same pricer the board uses) and projectGame (the engine).
//
//   node tools/headless_run.js selftest
//       engine loads, version is 2.7, a fixed game projects, the team DB builds from data/stats
//   node tools/headless_run.js teams [out.json]
//       build the team database from the seed rosters + data/stats/*.csv
//   node tools/headless_run.js slate <games.json> [--day YYYY-MM-DD] [--sims N] [--now ISO]
//       price a slate. games.json: [{away, home, awayP, homeP, line, over, under, start, wx:{temp, windOut}}]
//       Prints the app's own rows (status ok/skip, model, pW, edge, snap) as JSON.
//   node tools/headless_run.js replay [--sims N]
//       sanity check on data/season-2026/game-snapshots.json (see the note in cmdReplay)
//
// Read-only: writes nothing unless given an output path. No network: fetch is disabled
// inside the sandbox, so the app can never reach a feed from here. Feeds (schedule,
// probables, odds, weather) arrive as the games.json input, built by a later phase.
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const J = (...p) => path.join(ROOT, ...p);

function loadApp() {
  const html = fs.readFileSync(J("index.html"), "utf8");
  // The app's one inline script (the React/ReactDOM tags before it are external).
  const m = html.match(/<script>\n([\s\S]*?)\n<\/script>/);
  if (!m) throw new Error("index.html: inline app script not found");
  const inert = new Proxy(function () {}, { get: () => inert, apply: () => inert, construct: () => inert });
  const mem = new Map();
  const ctx = {
    console: { log() {}, warn() {}, error() {}, info() {} },   // the app's own logging is not our output
    setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {},
    queueMicrotask: () => {}, performance: { now: () => 0 },
    React: inert, ReactDOM: inert,
    document: inert, navigator: { userAgent: "node" },
    localStorage: {
      getItem: (k) => (mem.has(k) ? mem.get(k) : null),
      setItem: (k, v) => { mem.set(k, String(v)); },
      removeItem: (k) => { mem.delete(k); },
    },
    indexedDB: undefined,
    fetch: async () => { throw new Error("network disabled in headless_run"); },
    URL, TextEncoder, TextDecoder, Intl, Date, Math, JSON,
  };
  ctx.window = ctx; ctx.globalThis = ctx; ctx.self = ctx;
  vm.createContext(ctx);
  const exportLine = "\n;globalThis.__ING = { ENGINE_VERSION, CFG, PARKS, projectGame, projectSlate, planImport, " +
    "mergeSeedRosters, matchTeamDb, parkForTeam };";
  vm.runInContext(m[1] + exportLine, ctx, { filename: "index.html" });
  return ctx.__ING;
}

function buildTeams(ING, opts = {}) {
  const seeded = ING.mergeSeedRosters([], true);
  let teams = Array.isArray(seeded) ? seeded : (seeded.merged || seeded.teams || seeded.next);
  if (!Array.isArray(teams)) throw new Error("mergeSeedRosters returned no team list");
  const man = JSON.parse(fs.readFileSync(J("data/stats/manifest.json"), "utf8"));
  if (man.app !== "ingenuity" || !Array.isArray(man.datasets)) throw new Error("not an Ingenuity stats manifest");
  const log = [];
  for (const ds of man.datasets) {
    const text = fs.readFileSync(J("data/stats", ds.file), "utf8");
    const p = ING.planImport({ kind: ds.kind, text, teams, rosterMap: null, posMap: null, hand: null,
      deriveObpSlg: false, scope: null, penWindow: "season", rowsAre: ds.rowsAre || null });
    if (p.ok) { teams = p.next; log.push({ file: ds.file, ok: true, headline: p.headline, warns: p.warns || [] }); }
    else log.push({ file: ds.file, ok: false, err: p.err });
  }
  return { teams, manifest: { season: man.season, dataThrough: man.dataThrough, generatedAt: man.generatedAt }, imports: log };
}

function arg(name, dflt) {
  const i = process.argv.indexOf(name);
  return i > 0 ? process.argv[i + 1] : dflt;
}

function cmdSelftest() {
  const ING = loadApp();
  const out = { engine: ING.ENGINE_VERSION, checks: {} };
  out.checks.engine_is_2_7 = ING.ENGINE_VERSION === "2.7";
  const g = { park: "Comerica", line: 8, temp: 82, windOut: -2.4,
    awayOff: 0.319, awayPA: 4000, awaySP: 0.273, awaySPbf: 600, awaySPip: 5.4, awayPen: 0.309, awayPenBf: 900, awayOAA: 12, awayPenFatigue: -0.173,
    homeOff: 0.344, homePA: 4000, homeSP: 0.291, homeSPbf: 600, homeSPip: 5.4, homePen: 0.292, homePenBf: 900, homeOAA: -4, homePenFatigue: 0.089 };
  const r = ING.projectGame(g, 20000);
  out.fixed_game = { mean: +r.mean.toFixed(2), p10: r.p10, p90: r.p90, pOver: +r.pOver.toFixed(3) };
  out.checks.projects_a_plausible_total = r.mean > 5 && r.mean < 13 && r.p10 < r.mean && r.mean < r.p90;
  const T = buildTeams(ING);
  out.teams = T.teams.length;
  out.imports = T.imports.map((x) => `${x.file}: ${x.ok ? "ok" : "REFUSED " + x.err}`);
  out.checks.thirty_teams = T.teams.length === 30;
  out.checks.every_import_ok_or_current = T.imports.every((x) => x.ok || /nothing in it would change/.test(x.err || ""));
  out.ok = Object.values(out.checks).every(Boolean);
  console.log(JSON.stringify(out, null, 1));
  process.exit(out.ok ? 0 : 1);
}

function cmdTeams(outPath) {
  const ING = loadApp();
  const T = buildTeams(ING);
  const s = JSON.stringify({ engine: ING.ENGINE_VERSION, ...T }, null, 1);
  if (outPath) fs.writeFileSync(outPath, s); else console.log(s);
}

function cmdSlate(gamesPath) {
  if (!gamesPath) throw new Error("usage: slate <games.json>");
  const ING = loadApp();
  const { teams } = buildTeams(ING);
  const games = JSON.parse(fs.readFileSync(gamesPath, "utf8"));
  const day = arg("--day", new Date().toISOString().slice(0, 10));
  const sims = parseInt(arg("--sims", "0"), 10) || undefined;
  const now = arg("--now", null);
  // projectSlate skips games whose first pitch has passed by the clock; --now pins the clock for replays.
  const realNow = Date.now;
  if (now) Date.now = () => new Date(now).getTime();
  try {
    const rows = ING.projectSlate(games, teams, day, sims).map((r) => {
      const o = { ...r };
      for (const k of Object.keys(o)) if (typeof o[k] === "function") delete o[k];
      return o;
    });
    console.log(JSON.stringify({ engine: ING.ENGINE_VERSION, day, rows }, null, 1));
  } finally { Date.now = realNow; }
}

// Sanity check, not evidence. Re-prices each frozen 2026 v2.7 game that has a snapshot
// from the snapshot's own recorded inputs (park, weather, starter xwOBA, offense, pen,
// OAA, fatigue), as the app's re-score tool does. Inputs the snapshot doesn't keep (PA,
// BF, platoon splits, recent form weights) fall back to the same constants the app's
// re-score uses, so small gaps are expected. A large average gap would mean the sandboxed
// engine is not the engine that priced 2026.
function cmdReplay() {
  const ING = loadApp();
  const sims = parseInt(arg("--sims", "8000"), 10);
  const G = JSON.parse(fs.readFileSync(J("data/season-2026/game-snapshots.json"), "utf8")).games_list;
  const f = (v) => (v == null ? null : parseFloat(v));
  const diffs = [];
  for (const g of G) {
    const sn = g.proj && g.proj.snap;
    if (!sn || sn.eng !== "2.7" || g.proj.model == null) continue;
    if (sn.aOff == null || sn.hOff == null || sn.aSPx == null || sn.hSPx == null) continue;
    const line = g.proj.atLine != null ? f(g.proj.atLine) : 8.5;
    const p = ING.projectGame({
      park: sn.park || null, line, temp: sn.temp ?? null, windOut: sn.windOut ?? null,
      awayOff: f(sn.aOff), awayXoff: null, awayPA: 4000, awayRecent: f(sn.aRec), awayRecentPA: null, awayRecentBbk: null,
      awaySP: f(sn.aSPx), awaySPbf: 600, awaySPip: 5.4, awaySPera: null, awayPen: f(sn.aPen), awayPenBf: 900,
      awayOAA: f(sn.aOaa), awayPenFatigue: sn.aFat ?? null,
      homeOff: f(sn.hOff), homeXoff: null, homePA: 4000, homeRecent: f(sn.hRec), homeRecentPA: null, homeRecentBbk: null,
      homeSP: f(sn.hSPx), homeSPbf: 600, homeSPip: 5.4, homeSPera: null, homePen: f(sn.hPen), homePenBf: 900,
      homeOAA: f(sn.hOaa), homePenFatigue: sn.hFat ?? null,
    }, sims);
    diffs.push(p.mean - g.proj.model);
  }
  diffs.sort((a, b) => a - b);
  const mean = diffs.reduce((s, x) => s + x, 0) / diffs.length;
  const mad = diffs.reduce((s, x) => s + Math.abs(x), 0) / diffs.length;
  const q = (p) => +diffs[Math.floor(p * (diffs.length - 1))].toFixed(2);
  console.log(JSON.stringify({ engine: ING.ENGINE_VERSION, games: diffs.length, sims,
    mean_gap: +mean.toFixed(3), mean_abs_gap: +mad.toFixed(3), p10: q(0.1), median: q(0.5), p90: q(0.9) }, null, 1));
}

const cmd = process.argv[2];
try {
  if (cmd === "selftest") cmdSelftest();
  else if (cmd === "teams") cmdTeams(process.argv[3]);
  else if (cmd === "slate") cmdSlate(process.argv[3]);
  else if (cmd === "replay") cmdReplay();
  else { console.error(fs.readFileSync(__filename, "utf8").split("\n").slice(1, 23).join("\n")); process.exit(2); }
} catch (e) {
  console.error("headless_run:", e.message);
  process.exit(1);
}
