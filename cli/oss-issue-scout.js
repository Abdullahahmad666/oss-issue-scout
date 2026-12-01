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
  init                 Create a scout.json profile in the current folder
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

function init() {
  const dest = path.join(process.cwd(), "scout.json");
  if (fs.existsSync(dest)) {
    console.log(c.y("scout.json already exists here — edit it, or delete it and run init again."));
    return 0;
  }
  const profile = {
    _comment: "Your oss-issue-scout profile. Every option: " + REPO + "/blob/main/scout.example.json",
    preset: "beginner",
    languages: ["python", "typescript"],
    top: 10,
  };
  fs.writeFileSync(dest, JSON.stringify(profile, null, 2) + "\n");
  console.log(c.g(`✔ Created ${dest}`));
  console.log(`Edit it, then run: ${c.b("npx github:Abdullahahmad666/oss-issue-scout find")}`);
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
    case "init": return init();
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

process.exitCode = main(process.argv.slice(2));
