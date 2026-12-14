#!/usr/bin/env node
/*
 * oss-issue-scout CLI — install the Claude skill and run the issue finder.
 *
 *   npx github:Abdullahahmad666/oss-issue-scout install
 *   npx github:Abdullahahmad666/oss-issue-scout find --preset beginner --languages python
 *
 * No dependencies. Needs Node 16+ (and Python 3.10+ for `find`).
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const PKG_ROOT = path.resolve(__dirname, "..");
const SKILL_NAME = "oss-issue-scout";
const SKILL_SRC = path.join(PKG_ROOT, "skills", SKILL_NAME);
const SCRIPT = path.join(SKILL_SRC, "scripts", "find_issues.py");
const VERSION = require(path.join(PKG_ROOT, "package.json")).version;
const REPO = "https://github.com/Abdullahahmad666/oss-issue-scout";

const c = process.stdout.isTTY && !process.env.NO_COLOR
  ? { b: (s) => `\x1b[1m${s}\x1b[0m`, g: (s) => `\x1b[32m${s}\x1b[0m`, y: (s) => `\x1b[33m${s}\x1b[0m`, r: (s) => `\x1b[31m${s}\x1b[0m`, d: (s) => `\x1b[2m${s}\x1b[0m` }
  : { b: (s) => s, g: (s) => s, y: (s) => s, r: (s) => s, d: (s) => s };

const HELP = `
${c.b("oss-issue-scout")} v${VERSION} — find simple, unclaimed, impactful open-source issues

${c.b("Usage")}
  npx github:Abdullahahmad666/oss-issue-scout <command> [options]

${c.b("Commands")}
  install              Install the Claude skill (default: ~/.claude/skills, all projects)
    --project            …into ./.claude/skills instead (this project only)
    --dir <path>         …into a custom skills directory
    --force              Overwrite an existing install
  uninstall            Remove the skill (same --project / --dir options)
  find [options]       Run the issue finder now (needs Python 3.10+). Examples:
                         find --preset beginner --languages python,typescript
                         find --repos pallets/flask,fastapi/fastapi --top 5
                         find --orgs vercel --sort impact --format csv
                       Run "find --help" for every option.
  presets              List the built-in presets
  init                 Answer a few questions to create your scout.json profile
    --yes                  …skip the questions and use the defaults
    --file <name>          …write to another file (e.g. scout.local.json)
    --force                …overwrite an existing file
  package              Build oss-issue-scout-skill.zip (to upload to the Claude app)
  doctor               Check Python, GitHub token and where the skill is installed
  help                 Show this help

${c.b("Other ways to install")}
  npx skills add Abdullahahmad666/oss-issue-scout          ${c.d("# Claude Code, Cursor, Codex, …")}
  /plugin marketplace add Abdullahahmad666/oss-issue-scout ${c.d("# inside Claude Code")}

Docs: ${REPO}
`;

function parseFlags(args) {
  const flags = { _: [] };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--project" || a === "--force") flags[a.slice(2)] = true;
    else if (a === "--dir") flags.dir = args[++i];
    else flags._.push(a);
  }
  return flags;
}

function targetDir(flags) {
  if (flags.dir) return path.resolve(flags.dir, SKILL_NAME);
  const base = flags.project ? path.join(process.cwd(), ".claude") : path.join(os.homedir(), ".claude");
  return path.join(base, "skills", SKILL_NAME);
}

function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (entry.name === "__pycache__" || entry.name.endsWith(".pyc")) continue;
    const s = path.join(src, entry.name);
    const d = path.join(dest, entry.name);
    if (entry.isDirectory()) copyDir(s, d);
    else fs.copyFileSync(s, d);
  }
}

function install(flags) {
  const dest = targetDir(flags);
  if (fs.existsSync(dest) && !flags.force) {
    console.log(c.y(`Already installed at ${dest}`));
    console.log(`Run again with ${c.b("--force")} to update it.`);
    return 0;
  }
  if (fs.existsSync(dest)) fs.rmSync(dest, { recursive: true, force: true });
  copyDir(SKILL_SRC, dest);
  console.log(c.g(`✔ Installed the ${SKILL_NAME} skill to ${dest}`));
  console.log(`
Next:
  1. Give it a GitHub token (5,000 API calls/hour instead of 60):
       ${c.b("gh auth login")}   or set ${c.b("GITHUB_TOKEN")}
  2. Ask Claude: ${c.b('"Find me 5 good first issues in Python"')}
     or run now: ${c.b("npx github:Abdullahahmad666/oss-issue-scout find --preset beginner")}
`);
  return 0;
}

function uninstall(flags) {
  const dest = targetDir(flags);
  if (!fs.existsSync(dest)) {
    console.log(c.y(`Not installed at ${dest}`));
    return 0;
  }
  fs.rmSync(dest, { recursive: true, force: true });
  console.log(c.g(`✔ Removed ${dest}`));
  return 0;
}

function findPython() {
  const candidates = process.platform === "win32"
    ? [["py", ["-3"]], ["python", []], ["python3", []]]
    : [["python3", []], ["python", []]];
  for (const [cmd, pre] of candidates) {
    const r = spawnSync(cmd, [...pre, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], { encoding: "utf8" });
    if (r.status === 0) {
      const [maj, min] = r.stdout.trim().split(".").map(Number);
      if (maj > 3 || (maj === 3 && min >= 10)) return { cmd, pre, version: r.stdout.trim() };
    }
  }
  return null;
}

function runFinder(args) {
  const py = findPython();
  if (!py) {
    console.error(c.r("Python 3.10+ is needed for `find`. Install it from https://www.python.org/downloads/"));
    return 1;
  }
  const r = spawnSync(py.cmd, [...py.pre, SCRIPT, ...args], { stdio: "inherit" });
  return r.status === null ? 1 : r.status;
}

// ---------------------------------------------------------------------------
// Interactive profile builder: pick a number, several numbers, or type your own
// ---------------------------------------------------------------------------
const QUESTIONS = [
  { key: "languages", q: "Which languages can you work in?", multi: true,
    options: ["Python", "JavaScript", "TypeScript", "Go", "Rust", "Java"], def: [1, 3] },
  { key: "level", q: "How much open-source experience do you have?",
    options: ["This is my first PR", "A few PRs merged", "Comfortable, many PRs", "I maintain projects"], def: [1] },
  { key: "difficulty", q: "What difficulty do you want?", multi: true,
    options: ["Tiny (under an hour)", "Easy (a few hours)", "Medium (a day or two)", "Hard (several days or more)"], def: [2] },
  { key: "kind", q: "What kind of work do you want?", multi: true,
    options: ["Anything", "Docs & typos", "Tests", "Bug fixes", "Features / DX"], def: [1] },
  { key: "where", q: "Where should I look?",
    options: ["Any active project", "Specific repos", "Companies / orgs", "Topics (AI, web, CLI…)"], def: [1],
    follow: { 2: "Repos (owner/name, comma-separated): ", 3: "Orgs (comma-separated): ", 4: "Topics (comma-separated, e.g. machine-learning,cli): " } },
  { key: "size", q: "Project size?",
    options: ["Any (300★+)", "Small–medium (300–5k★, less competition)", "Big names (5k★+)", "Avoid mega-repos (≤ 20k★)"], def: [1] },
  { key: "sort", q: "What matters most in ranking?",
    options: ["Balanced", "Easiest first", "Biggest impact", "Newest issues"], def: [1] },
  { key: "top", q: "How many picks per run?", options: ["3", "5", "10", "15"], def: [3] },
];

// Line reader that works both when a person types and when answers are piped in
// (rl.question drops lines that arrive before it is called).
function lineReader() {
  const rl = require("readline").createInterface({ input: process.stdin, terminal: process.stdin.isTTY });
  const queue = [];
  const waiting = [];
  let closed = false;
  rl.on("line", (line) => (waiting.length ? waiting.shift()(line) : queue.push(line)));
  rl.on("close", () => { closed = true; while (waiting.length) waiting.shift()(""); });
  return {
    ask(text) {
      process.stdout.write(text);
      if (queue.length) { const l = queue.shift(); if (!process.stdin.isTTY) process.stdout.write(l + "\n"); return Promise.resolve(l.trim()); }
      if (closed) { process.stdout.write("\n"); return Promise.resolve(""); }
      return new Promise((resolve) => waiting.push((l) => { if (!process.stdin.isTTY) process.stdout.write(l + "\n"); resolve((l || "").trim()); }));
    },
    close() { rl.close(); },
  };
}

function splitList(s) {
  return s.split(",").map((x) => x.trim()).filter(Boolean);
}

async function interview(useDefaults) {
  const answers = {};
  const rl = useDefaults ? null : lineReader();
  if (rl) console.log(c.d("Type a number (or several, like 1,3), your own answer, or press Enter for the default.\n"));
  for (const item of QUESTIONS) {
    let picked = item.def.map((n) => item.options[n - 1]);
    let custom = null;
    if (rl) {
      console.log(c.b(item.q) + (item.multi ? c.d("  (pick one or more)") : ""));
      item.options.forEach((o, i) => console.log(`  ${i + 1}) ${o}${item.def.includes(i + 1) ? c.d("  ← default") : ""}`));
      const a = await rl.ask("> ");
      const nums = a.split(/[\s,]+/).filter(Boolean);
      if (a && nums.every((n) => /^\d+$/.test(n) && +n >= 1 && +n <= item.options.length)) {
        picked = (item.multi ? nums : nums.slice(0, 1)).map((n) => item.options[+n - 1]);
      } else if (a) {
        custom = a; // typed their own answer
        picked = [];
      }
      if (item.follow && !custom) {
        const idx = item.options.indexOf(picked[0]) + 1;
        if (item.follow[idx]) custom = await rl.ask("  " + item.follow[idx]);
      }
      console.log("");
    }
    answers[item.key] = { picked, custom };
  }
  if (rl) rl.close();
  return answers;
}

function toProfile(ans) {
  const p = {};
  const has = (key, label) => ans[key].picked.some((x) => x.startsWith(label));
  // languages
  const langs = ans.languages.picked.map((x) => x.toLowerCase());
  if (ans.languages.custom) langs.push(...splitList(ans.languages.custom.toLowerCase()));
  p.languages = [...new Set(langs)];
  // level → preset
  const level = ["This is my first PR", "A few PRs merged", "Comfortable, many PRs", "I maintain projects"];
  const presetFor = ["beginner", "intermediate", "advanced", "high-impact"];
  const li = level.indexOf(ans.level.picked[0]);
  p.preset = li >= 0 ? presetFor[li] : "beginner";
  // difficulty
  const levels = [];
  if (has("difficulty", "Tiny") || has("difficulty", "Easy")) levels.push("easy");
  if (has("difficulty", "Medium")) levels.push("medium");
  if (has("difficulty", "Hard")) levels.push("hard");
  if (ans.difficulty.custom) {
    for (const w of splitList(ans.difficulty.custom.toLowerCase())) {
      if (["easy", "medium", "hard"].includes(w) && !levels.includes(w)) levels.push(w);
    }
  }
  if (levels.length) p.difficulty = levels;
  if (has("difficulty", "Tiny") && levels.length === 1) { p.max_complexity = 2; p.days = 14; }
  // kind of work
  if (!has("kind", "Anything") && !has("kind", "Features")) {
    const req = [];
    if (has("kind", "Docs")) req.push("documentation", "docs", "typo");
    if (has("kind", "Bug")) req.push("bug", "type: bug", "kind/bug", "regression", "crash");
    if (req.length) p.require_labels_any = req;
    if (has("kind", "Tests") && !req.length) p.keywords = ["test"];
  }
  if (ans.kind.custom) p.keywords = splitList(ans.kind.custom);
  // where
  const w = ans.where;
  if (w.custom) {
    if (has("where", "Specific repos") || /\w\/\w/.test(w.custom)) p.repos = splitList(w.custom);
    else if (has("where", "Companies")) p.orgs = splitList(w.custom);
    else p.topics = splitList(w.custom.toLowerCase());
  }
  // size
  if (has("size", "Small")) { p.min_stars = 300; p.max_stars = 5000; }
  else if (has("size", "Big")) p.min_stars = 5000;
  else if (has("size", "Avoid")) p.max_stars = 20000;
  // ranking
  const sorts = { "Balanced": "score", "Easiest first": "easiest", "Biggest impact": "impact", "Newest issues": "newest" };
  if (ans.sort.picked[0]) p.sort = sorts[ans.sort.picked[0]];
  // picks
  const top = parseInt(ans.top.custom || ans.top.picked[0], 10);
  p.top = Number.isFinite(top) && top > 0 ? top : 10;
  return p;
}

function summarize(p) {
  const parts = [`preset ${p.preset}`];
  if (p.repos) parts.push("repos " + p.repos.join(", "));
  if (p.orgs) parts.push("orgs " + p.orgs.join(", "));
  if (p.languages.length) parts.push(p.languages.join(", "));
  if (p.topics) parts.push("topics " + p.topics.join(", "));
  if (p.difficulty) parts.push(p.difficulty.join("/"));
  if (p.max_complexity) parts.push(`complexity ≤ ${p.max_complexity}`);
  if (p.require_labels_any) parts.push("only " + p.require_labels_any.slice(0, 3).join("/"));
  if (p.sort) parts.push(`sort ${p.sort}`);
  parts.push(`top ${p.top}`);
  return parts.join(" · ");
}

async function init(args) {
  const useDefaults = args.includes("--yes") || args.includes("-y");
  const fi = args.indexOf("--file");
  const dest = path.resolve(fi >= 0 && args[fi + 1] ? args[fi + 1] : "scout.json");
  if (fs.existsSync(dest) && !args.includes("--force")) {
    console.log(c.y(`${path.basename(dest)} already exists. Run with --force to overwrite it, or --file <name> to write elsewhere.`));
    return 0;
  }
  console.log(c.b("\nLet's set up your oss-issue-scout profile.\n"));
  const profile = toProfile(await interview(useDefaults));
  const out = { _summary: summarize(profile), ...profile };
  fs.writeFileSync(dest, JSON.stringify(out, null, 2) + "\n");
  console.log(c.g(`✔ Saved ${dest}`));
  console.log(`  ${out._summary}`);
  console.log(`\nRun: ${c.b("npx github:Abdullahahmad666/oss-issue-scout find" + (path.basename(dest) === "scout.json" ? "" : ` --config ${path.basename(dest)}`))}`);
  return 0;
}

function packageZip() {
  const py = findPython();
  const out = path.join(process.cwd(), `${SKILL_NAME}-skill.zip`);
  if (py) {
    const code = `import shutil,sys; shutil.make_archive(sys.argv[1][:-4], 'zip', sys.argv[2], sys.argv[3])`;
    const r = spawnSync(py.cmd, [...py.pre, "-c", code, out, path.dirname(SKILL_SRC), SKILL_NAME], { stdio: "inherit" });
    if (r.status === 0) {
      console.log(c.g(`✔ Created ${out}`));
      console.log("Upload it in the Claude app's skills settings.");
      return 0;
    }
  }
  console.error(c.r("Could not build the zip (needs Python). Zip the skills/oss-issue-scout folder by hand instead."));
  return 1;
}

function doctor() {
  let ok = true;
  const py = findPython();
  console.log(py ? c.g(`✔ Python ${py.version} (${py.cmd})`) : c.r("✘ Python 3.10+ not found — needed for `find`"));
  ok = ok && !!py;
  const tokenEnv = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
  const gh = spawnSync("gh", ["auth", "token"], { encoding: "utf8" });
  if (tokenEnv) console.log(c.g("✔ GitHub token found in GITHUB_TOKEN / GH_TOKEN"));
  else if (gh.status === 0 && gh.stdout.trim()) console.log(c.g("✔ GitHub token from `gh auth`"));
  else console.log(c.y("! No GitHub token — limited to 60 API calls/hour. Run `gh auth login` or set GITHUB_TOKEN."));
  for (const [label, dir] of [["global", targetDir({})], ["project", targetDir({ project: true })]]) {
    console.log(fs.existsSync(path.join(dir, "SKILL.md"))
      ? c.g(`✔ Skill installed (${label}): ${dir}`)
      : c.d(`· Skill not installed (${label}): ${dir}`));
  }
  return ok ? 0 : 1;
}

function main(argv) {
  const [cmd, ...rest] = argv;
  switch (cmd) {
    case "install": return install(parseFlags(rest));
    case "uninstall": case "remove": return uninstall(parseFlags(rest));
    case "find": case "run": return runFinder(rest);
    case "presets": return runFinder(["--list-presets"]);
    case "init": return init(rest);
    case "package": case "zip": return packageZip();
    case "doctor": return doctor();
    case "-v": case "--version": case "version": console.log(VERSION); return 0;
    case undefined: case "help": case "-h": case "--help": console.log(HELP); return 0;
    default:
      console.error(c.r(`Unknown command: ${cmd}`));
      console.log(HELP);
      return 1;
  }
}

Promise.resolve(main(process.argv.slice(2))).then((code) => { process.exitCode = code; });
