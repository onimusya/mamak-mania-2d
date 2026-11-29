#!/usr/bin/env node
// Rebuilds progress/data.json for the live progress page (AGENTS.md section 7).
//
// Sources: docs/tasks/<status>/*.md, docs/SPEC.md section 17 (criteria F1-F8, E1-E7, X1-X4),
// progress/evidence/<task-id>/ (screenshots, test result files, verdict*.json) and the
// hand-kept progress/manual.json. The output depends only on those files, so a second run
// with no changes writes nothing. Git facts (latest build, recent commits) are not stored
// here: committing data.json would change them. The build writes them to build.json.
//
// Usage:
//   node scripts/progress/update.mjs                         rebuild data.json
//   node scripts/progress/update.mjs --check                 exit 1 if data.json is out of date
//   node scripts/progress/update.mjs --screenshot <file> --screen <name> --viewport <name> [--task <id>] [--caption <text>]
//   node scripts/progress/update.mjs --verdict --task <id> --critic <name> --result PASS|FAIL --gap <text> [--evidence <path>]
//   node scripts/progress/update.mjs --blocker <text> [--task <id>]      | --clear-blocker <text>
//   node scripts/progress/update.mjs --next-gap <text> [--task <id>]     | --clear-next-gap <text>
//   node scripts/progress/update.mjs --test --kind unit|e2e|perf|load --label <text> --result <measured text> [--file <path>] [--task <id>]
//   node scripts/progress/update.mjs --criterion <F1> --status not-started|in-progress|done|blocked [--note <text>] [--evidence <path>]
// File arguments are paths relative to the repo root or to progress/. Every add is an upsert.

import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const PROGRESS = join(ROOT, 'progress');
const DATA_FILE = join(PROGRESS, 'data.json');
const MANUAL_FILE = join(PROGRESS, 'manual.json');
const EVIDENCE_DIR = join(PROGRESS, 'evidence');
const TASK_STATUSES = ['pending', 'in-progress', 'testing', 'done', 'failed'];
const CRITERION_STATUSES = ['not-started', 'in-progress', 'done', 'blocked'];
const VIEWPORTS = ['desktop-1080', 'desktop-720', 'iphone-14-landscape', 'pixel-7-landscape', 'iphone-14-portrait'];
const VIEWPORT_ALIASES = { 'pixel-7': 'pixel-7-landscape', 'iphone-14': 'iphone-14-landscape' };
const IMAGE_EXT = /\.(png|webp|jpe?g|gif)$/i;
const FILLER_WORDS = new Set(['final', 'pages', 'page', 'review', 'live', 'inspection', 'clean', 'fresh', 'clone', 'deployed']);

/** Reads text from a file that may be UTF-8, UTF-8 with BOM or UTF-16 (PowerShell redirects). */
function readText(file) {
  const buf = readFileSync(file);
  if (buf.length >= 2 && buf[0] === 0xff && buf[1] === 0xfe) return buf.subarray(2).toString('utf16le');
  if (buf.length >= 3 && buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) return buf.subarray(3).toString('utf8');
  return buf.toString('utf8');
}

const BINARY_EXT = /\.(png|webp|gif|jpe?g|mp3|ogg|wav|woff2?|ttf)$/i;
/** File size as committed. .gitattributes sets `* text=auto eol=lf`, so a text file in a CRLF checkout counts one byte less per line break. Git's own test for text: no NUL byte in the first 8000 bytes. */
function committedSize(file) {
  const buf = readFileSync(file);
  if (BINARY_EXT.test(file) || buf.subarray(0, 8000).includes(0)) return buf.length;
  let n = buf.length;
  for (let i = 0; i + 1 < buf.length; i++) if (buf[i] === 0x0d && buf[i + 1] === 0x0a) n--;
  return n;
}const posix = (p) => p.split(sep).join('/');
const clean = (s) => s.replace(/\*\*/g, '').replace(/`/g, '').trim();
const taskNumber = (id) => Number((/-(\d+)$/.exec(id) ?? [])[1] ?? 0);

function readJson(file, fallback) {
  if (!existsSync(file)) return fallback;
  return JSON.parse(readText(file));
}

// ---------------------------------------------------------------- tasks

function sections(text) {
  const out = {};
  let current = '_head';
  out[current] = [];
  for (const line of text.split('\n')) {
    const m = /^## (.+?)\s*$/.exec(line);
    if (m) {
      current = m[1].toLowerCase();
      out[current] = [];
    } else out[current].push(line);
  }
  return Object.fromEntries(Object.entries(out).map(([k, v]) => [k, v.join('\n').trim()]));
}

function parseVerdicts(taskId, sectionText) {
  const re = /Critic verdict:\s*\**\s*(PASS|FAIL)/gi;
  const hits = [...sectionText.matchAll(re)];
  return hits.map((hit, i) => {
    const end = i + 1 < hits.length ? hits[i + 1].index : sectionText.length;
    const chunk = sectionText.slice(hit.index, end);
    const critic = /\(([^)]*)\)/.exec(chunk);
    const gap = /Biggest remaining gap:?\**:?\s*([^\n]+)/i.exec(chunk);
    const sha = /\b[0-9a-f]{40}\b/.exec(chunk);
    const evidence = /`((?:progress\/)?evidence\/[^`]+)`/.exec(chunk);
    return {
      task: taskId,
      critic: critic ? clean(critic[1]) : 'wf-code-reviewer',
      result: hit[1].toUpperCase(),
      gap: gap ? clean(gap[1]) : '',
      commit: sha ? sha[0] : '',
      evidence: evidence ? posix(evidence[1]).replace(/^progress\//, '') : `evidence/${taskId}/`,
      source: `docs/tasks/${taskId}`,
    };
  });
}

function parseTasks() {
  const tasks = [];
  const verdicts = [];
  const blockers = [];
  for (const folder of TASK_STATUSES) {
    const dir = join(ROOT, 'docs', 'tasks', folder);
    if (!existsSync(dir)) continue;
    for (const name of readdirSync(dir).sort()) {
      if (!/^task-\d{8}-\d+\.md$/.test(name)) continue;
      const id = name.replace(/\.md$/, '');
      const text = readText(join(dir, name)).replace(/\r\n/g, '\n');
      const title = (/^#\s+task-\d{8}-\d+:\s*(.+)$/m.exec(text) ?? [])[1] ?? id;
      const fields = {};
      for (const m of text.matchAll(/^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|\s*$/gm)) fields[m[1].toLowerCase()] = m[2];
      const secs = sections(text);
      tasks.push({
        id,
        number: taskNumber(id),
        title: clean(title),
        folder,
        statusField: fields['status'] ?? '',
        statusMatchesFolder: (fields['status'] ?? '') === folder,
        phase: fields['phase'] ?? '',
        builder: fields['builder'] ?? '',
        critic: fields['critic'] ?? '',
        judges: fields['judges'] ?? '',
        dependsOn: fields['depends on'] ?? '',
        budget: fields['budget'] ?? '',
        created: fields['created'] ?? '',
        started: fields['started'] ?? '',
        finished: fields['finished'] ?? '',
        file: `docs/tasks/${folder}/${name}`,
      });
      verdicts.push(...parseVerdicts(id, secs['critic verdict'] ?? ''));
      if (folder === 'failed') {
        const notes = (secs['failure notes'] ?? '').split('\n').map((l) => clean(l)).filter((l) => l && !l.startsWith('('));
        blockers.push({ task: id, text: `${id} failed critic review. ${notes.slice(-1)[0] ?? 'See the failure notes in the task file.'}`.trim(), source: 'failed folder' });
      }
    }
  }
  tasks.sort((a, b) => a.number - b.number);
  return { tasks, verdicts, blockers };
}

// ---------------------------------------------------------------- SPEC criteria

function parseCriteria() {
  const text = readText(join(ROOT, 'docs', 'SPEC.md')).replace(/\r\n/g, '\n');
  const start = text.indexOf('## 17.');
  const end = text.indexOf('## 18.');
  const phases = [];
  for (const line of text.slice(start, end > start ? end : undefined).split('\n')) {
    const ph = /^### (Phase \d+: .+?)\s*$/.exec(line);
    if (ph) {
      phases.push({ name: ph[1], criteria: [] });
      continue;
    }
    const cr = /^- \*\*([FEX]\d+) ([^*]+?)\.\*\*\s*(.*)$/.exec(line);
    if (cr && phases.length > 0) phases[phases.length - 1].criteria.push({ id: cr[1], title: cr[2], text: clean(cr[3]) });
  }
  return phases;
}

// ---------------------------------------------------------------- evidence

function listFiles(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...listFiles(full));
    else out.push(full);
  }
  return out;
}

function guessScreenshot(file, task) {
  const base = file.replace(/\.[^.]+$/, '').toLowerCase();
  const viewport = [...VIEWPORTS, ...Object.keys(VIEWPORT_ALIASES)].sort((a, b) => b.length - a.length).find((v) => base.includes(v));
  const canonical = viewport ? (VIEWPORT_ALIASES[viewport] ?? viewport) : 'unknown';
  const rest = viewport ? base.replace(viewport, '-') : base;
  const words = rest.split(/[^a-z0-9]+/).filter((w) => w && !FILLER_WORDS.has(w));
  return { file: `evidence/${task}/${file}`, task, screen: words.length > 0 ? words.join('-') : 'unlabelled', viewport: canonical, caption: '' };
}

function parseTestFile(task, name, full) {
  if (/e2e-results\.json$/i.test(name)) {
    let json;
    try {
      json = JSON.parse(readText(full));
    } catch {
      return null;
    }
    const s = json?.stats;
    if (s && typeof s.expected === 'number') {
      return {
        kind: 'e2e',
        label: `Playwright (${name})`,
        result: `${s.expected} passed, ${s.unexpected} failed, ${s.flaky} flaky, ${s.skipped} skipped in ${Math.round(s.duration)} ms`,
      };
    }
    return null;
  }
  if (/unit-tests?.*\.txt$/i.test(name)) {
    const text = readText(full);
    const counts = (line) => ({ passed: Number((/(\d+) passed/.exec(line) ?? [])[1] ?? 0), failed: Number((/(\d+) failed/.exec(line) ?? [])[1] ?? 0) });
    const tests = /^\s*Tests\s+(.+)$/m.exec(text);
    const files = /^\s*Test Files\s+(.+)$/m.exec(text);
    const dur = /Duration\s+(\d+(?:\.\d+)?\s*m?s)/.exec(text);
    if (!tests || !files) return null;
    const t = counts(tests[1]);
    const f = counts(files[1]);
    return { kind: 'unit', label: `Vitest (${name})`, result: `Tests: ${t.passed} passed, ${t.failed} failed. Files: ${f.passed} passed, ${f.failed} failed${dur ? `. Duration ${dur[1]}` : ''}` };
  }
  return null;
}

function scanEvidence() {
  const evidence = {};
  const screenshots = [];
  const tests = [];
  const verdicts = [];
  if (!existsSync(EVIDENCE_DIR)) return { evidence, screenshots, tests, verdicts };
  for (const task of readdirSync(EVIDENCE_DIR).sort()) {
    const dir = join(EVIDENCE_DIR, task);
    if (!statSync(dir).isDirectory()) continue;
    evidence[task] = [];
    for (const full of listFiles(dir)) {
      const rel = posix(relative(dir, full));
      evidence[task].push({ name: rel, bytes: committedSize(full) });
      if (IMAGE_EXT.test(rel)) screenshots.push(guessScreenshot(rel, task));
      const t = parseTestFile(task, rel, full);
      if (t) tests.push({ ...t, task, file: `evidence/${task}/${rel}`, source: 'evidence' });
      if (/^verdict.*\.json$/i.test(rel)) {
        const v = readJson(full, null);
        if (v && typeof v.result === 'string') {
          verdicts.push({
            task: v.task ?? task,
            critic: v.critic ?? '',
            result: String(v.result).toUpperCase(),
            gap: v.gap ?? '',
            commit: v.commit ?? '',
            evidence: v.evidence ?? `evidence/${task}/${rel}`,
            source: `evidence/${task}/${rel}`,
          });
        }
      }
    }
  }
  return { evidence, screenshots, tests, verdicts };
}

// ---------------------------------------------------------------- manual overrides

const emptyManual = () => ({ criteria: {}, screenshots: [], verdicts: [], tests: [], blockers: [], nextGaps: [] });

function loadManual() {
  return { ...emptyManual(), ...readJson(MANUAL_FILE, {}) };
}

function saveManual(manual) {
  const sortedCriteria = Object.fromEntries(Object.entries(manual.criteria).sort(([a], [b]) => a.localeCompare(b, 'en', { numeric: true })));
  writeIfChanged(MANUAL_FILE, JSON.stringify({ ...manual, criteria: sortedCriteria }, null, 2) + '\n');
}

function writeIfChanged(file, content) {
  if (existsSync(file) && readText(file) === content) return false;
  writeFileSync(file, content, 'utf8');
  return true;
}

/** Resolves a user-given file to a path relative to progress/, and checks it exists. */
function progressRelative(arg) {
  const candidates = [resolve(process.cwd(), arg), join(ROOT, arg), join(PROGRESS, arg)];
  const found = candidates.find((c) => existsSync(c));
  if (!found) throw new Error(`File not found: ${arg}`);
  const rel = posix(relative(PROGRESS, found));
  if (rel.startsWith('..')) throw new Error(`File must be inside progress/: ${arg}`);
  return rel;
}

function upsert(list, entry, keyFn) {
  const key = keyFn(entry);
  const i = list.findIndex((e) => keyFn(e) === key);
  if (i >= 0) list[i] = { ...list[i], ...entry };
  else list.push(entry);
}

function applyCli(values, manual) {
  let changed = false;
  const need = (name) => {
    if (!values[name]) throw new Error(`Missing --${name}`);
    return values[name];
  };
  if (values.screenshot) {
    const file = progressRelative(values.screenshot);
    const task = values.task ?? (/^evidence\/([^/]+)\//.exec(file) ?? [])[1] ?? '';
    const viewport = need('viewport');
    if (!VIEWPORTS.includes(viewport)) throw new Error(`--viewport must be one of ${VIEWPORTS.join(', ')}`);
    upsert(manual.screenshots, { file, task, screen: need('screen'), viewport, caption: values.caption ?? '' }, (e) => e.file);
    changed = true;
  }
  if (values.verdict) {
    const result = need('result').toUpperCase();
    if (result !== 'PASS' && result !== 'FAIL') throw new Error('--result must be PASS or FAIL');
    const entry = { task: need('task'), critic: need('critic'), result, gap: need('gap'), commit: values.commit ?? '', evidence: values.evidence ? progressRelative(values.evidence) : `evidence/${need('task')}/`, source: 'manual' };
    upsert(manual.verdicts, entry, (e) => `${e.task}|${e.critic}|${e.result}|${e.commit}`);
    changed = true;
  }
  if (values.blocker) {
    upsert(manual.blockers, { task: values.task ?? '', text: values.blocker, source: 'manual' }, (e) => e.text);
    changed = true;
  }
  if (values['clear-blocker']) {
    manual.blockers = manual.blockers.filter((e) => e.text !== values['clear-blocker']);
    changed = true;
  }
  if (values['next-gap']) {
    upsert(manual.nextGaps, { task: values.task ?? '', text: values['next-gap'], source: 'manual' }, (e) => e.text);
    changed = true;
  }
  if (values['clear-next-gap']) {
    manual.nextGaps = manual.nextGaps.filter((e) => e.text !== values['clear-next-gap']);
    changed = true;
  }
  if (values.test) {
    const entry = { kind: need('kind'), label: need('label'), result: need('result'), task: values.task ?? '', file: values.file ? progressRelative(values.file) : '', source: 'manual' };
    upsert(manual.tests, entry, (e) => `${e.kind}|${e.label}|${e.task}`);
    changed = true;
  }
  if (values.criterion) {
    const status = need('status');
    if (!CRITERION_STATUSES.includes(status)) throw new Error(`--status must be one of ${CRITERION_STATUSES.join(', ')}`);
    const prev = manual.criteria[values.criterion] ?? { evidence: [] };
    const evidence = [...prev.evidence];
    if (values.evidence && !evidence.includes(progressRelative(values.evidence))) evidence.push(progressRelative(values.evidence));
    manual.criteria[values.criterion] = { status, note: values.note ?? prev.note ?? '', evidence };
    changed = true;
  }
  return changed;
}

// ---------------------------------------------------------------- build

function build(manual) {
  const { tasks, verdicts: taskVerdicts, blockers: failedBlockers } = parseTasks();
  const ev = scanEvidence();
  const phases = parseCriteria().map((p) => ({
    name: p.name,
    criteria: p.criteria.map((c) => {
      const m = manual.criteria[c.id] ?? {};
      return { ...c, status: m.status ?? 'not-started', note: m.note ?? '', evidence: m.evidence ?? [] };
    }),
  }));

  const manualShots = new Map(manual.screenshots.map((s) => [s.file, s]));
  const screenshots = ev.screenshots.map((s) => ({ ...s, ...(manualShots.get(s.file) ?? {}) }));
  for (const s of manual.screenshots) if (!screenshots.some((x) => x.file === s.file) && existsSync(join(PROGRESS, s.file))) screenshots.push(s);
  for (const s of screenshots) {
    const where = VIEWPORTS.includes(s.viewport) ? ` at ${s.viewport}` : '';
    s.alt = `Screenshot of ${s.screen}${where} from ${s.task}${s.caption ? `: ${s.caption}` : ''}`;
  }
  screenshots.sort((a, b) => taskNumber(b.task) - taskNumber(a.task) || a.screen.localeCompare(b.screen) || a.viewport.localeCompare(b.viewport) || a.file.localeCompare(b.file));

  // Verdicts of one task keep their order: attempts in the task file first (file order, none dropped),
  // then evidence and manual records (duplicates dropped). Attempt N is the Nth verdict of the task and
  // the highest attempt is the task's current verdict.
  const seen = new Set();
  const key = (v) => `${v.task}|${v.result}|${v.commit}|${v.critic}`;
  for (const v of taskVerdicts) seen.add(key(v));
  const extra = [...ev.verdicts, ...manual.verdicts].filter((v) => {
    if (seen.has(key(v))) return false;
    seen.add(key(v));
    return true;
  });
  const attempts = new Map();
  const uniqueVerdicts = [...taskVerdicts, ...extra].map((v) => {
    const attempt = (attempts.get(v.task) ?? 0) + 1;
    attempts.set(v.task, attempt);
    return { ...v, attempt };
  });
  uniqueVerdicts.sort((a, b) => taskNumber(b.task) - taskNumber(a.task) || b.attempt - a.attempt);

  const tests = [...ev.tests, ...manual.tests].sort((a, b) => taskNumber(b.task) - taskNumber(a.task) || a.kind.localeCompare(b.kind) || a.label.localeCompare(b.label));

  // Next gaps: the biggest remaining gap of each task's current (highest attempt) verdict, unless it says "none".
  // Earlier verdicts are resolved history and never feed this list.
  const latestByTask = new Map();
  for (const v of uniqueVerdicts) if (!latestByTask.has(v.task)) latestByTask.set(v.task, v);
  const derivedGaps = [...latestByTask.values()].filter((v) => v.gap && !/^none\b/i.test(v.gap)).map((v) => ({ task: v.task, text: v.gap, source: `verdict ${v.result}` }));

  const counts = Object.fromEntries(TASK_STATUSES.map((s) => [s, tasks.filter((t) => t.folder === s).length]));
  return {
    schema: 1,
    repo: {
      name: 'onimusya/mamak-mania-2d',
      url: 'https://github.com/onimusya/mamak-mania-2d',
      pagesUrl: 'https://onimusya.github.io/mamak-mania-2d/',
      actionsUrl: 'https://github.com/onimusya/mamak-mania-2d/actions/workflows/ci-deploy.yml',
    },
    phases,
    tasks,
    taskCounts: counts,
    screenshots,
    verdicts: uniqueVerdicts,
    tests,
    blockers: [...failedBlockers, ...manual.blockers],
    nextGaps: [...derivedGaps, ...manual.nextGaps],
    evidence: ev.evidence,
  };
}

function main() {
  const { values } = parseArgs({
    options: {
      check: { type: 'boolean' },
      screenshot: { type: 'string' },
      screen: { type: 'string' },
      viewport: { type: 'string' },
      caption: { type: 'string' },
      task: { type: 'string' },
      verdict: { type: 'boolean' },
      critic: { type: 'string' },
      result: { type: 'string' },
      gap: { type: 'string' },
      commit: { type: 'string' },
      evidence: { type: 'string' },
      blocker: { type: 'string' },
      'clear-blocker': { type: 'string' },
      'next-gap': { type: 'string' },
      'clear-next-gap': { type: 'string' },
      test: { type: 'boolean' },
      kind: { type: 'string' },
      label: { type: 'string' },
      file: { type: 'string' },
      criterion: { type: 'string' },
      status: { type: 'string' },
      note: { type: 'string' },
    },
    strict: true,
  });
  const manual = loadManual();
  if (!values.check && applyCli(values, manual)) saveManual(manual);
  const content = JSON.stringify(build(manual), null, 2) + '\n';
  if (values.check) {
    const current = existsSync(DATA_FILE) ? readText(DATA_FILE) : '';
    if (current !== content) {
      console.error('progress/data.json is out of date. Run: node scripts/progress/update.mjs');
      process.exit(1);
    }
    console.log('progress/data.json is up to date.');
    return;
  }
  console.log(writeIfChanged(DATA_FILE, content) ? 'progress/data.json updated.' : 'progress/data.json unchanged.');
}

try {
  main();
} catch (err) {
  console.error(err instanceof Error ? err.message : err);
  process.exit(2);
}
