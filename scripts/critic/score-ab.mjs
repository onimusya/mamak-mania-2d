#!/usr/bin/env node
// Unseals the A/B keys and scores the judges' answers (AGENTS.md section 5, rule 4).
// Pass for a pair = at least 2 of 3 judges prefer ours. Run this only after all judges answered.
//
// Usage:
//   node scripts/critic/score-ab.mjs --answers <answers.json> [--keys <dir|key.json>] [--out <result.json>] [--judges 3] [--need 2]
//
// answers.json maps a pair id (the file name of the pair PNG without .png) to the judges' answers:
//   { "pair-1a2b3c4d": [
//       { "judge": "judge-1", "answer": "A", "reasons": "...", "weakness": "..." },
//       { "judge": "judge-2", "answer": "tie" },
//       { "judge": "judge-3", "answer": "B" } ] }
// "answer" is "A", "B" or "tie". A tie counts for neither side.
// Exit code: 0 every pair passes, 1 at least one pair fails, 2 bad input.

import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';

function fail(message) {
  console.error(message);
  process.exit(2);
}

function readJson(file) {
  try {
    return JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
  } catch (err) {
    return fail(`Cannot read JSON from ${file}: ${err.message}`);
  }
}

function loadKeys(path) {
  if (!existsSync(path)) fail(`Keys not found: ${path}`);
  const files = statSync(path).isDirectory() ? readdirSync(path).filter((f) => f.endsWith('.key.json')).map((f) => join(path, f)) : [path];
  const keys = new Map();
  for (const file of files) {
    const key = readJson(file);
    if (!key.pair || !['A', 'B'].includes(key.ours)) fail(`Not a valid key file: ${file}`);
    keys.set(key.pair, key);
  }
  return keys;
}

/** Normalises {pair: [answers]} or [{pair, judge, answer}] into a Map of pair -> answers. */
function loadAnswers(file) {
  const raw = readJson(file);
  const map = new Map();
  if (Array.isArray(raw)) {
    for (const a of raw) {
      if (!a.pair) fail('Every entry in an answers array needs a "pair" field.');
      map.set(a.pair, [...(map.get(a.pair) ?? []), a]);
    }
  } else {
    for (const [pair, list] of Object.entries(raw)) map.set(pair, list);
  }
  return map;
}

/** Scores one pair. `need` is the number of judges who must prefer ours. */
function scorePair(key, answers, judgeCount, need) {
  if (answers.length !== judgeCount) throw new Error(`${key.pair}: expected ${judgeCount} judge answers, got ${answers.length}`);
  const names = new Set(answers.map((a) => a.judge));
  if (names.size !== answers.length) throw new Error(`${key.pair}: judge names must be unique and present`);
  const perJudge = answers.map((a) => {
    const side = String(a.answer ?? '').trim().toUpperCase();
    if (!['A', 'B', 'TIE'].includes(side)) throw new Error(`${key.pair}: ${a.judge} answered "${a.answer}", expected A, B or tie`);
    const preferred = side === 'TIE' ? 'tie' : side === key.ours ? 'ours' : 'reference';
    return { judge: a.judge, answer: side === 'TIE' ? 'tie' : side, preferred, reasons: a.reasons ?? '', weakness: a.weakness ?? '' };
  });
  const count = (p) => perJudge.filter((j) => j.preferred === p).length;
  const oursVotes = count('ours');
  return { pair: key.pair, oursSide: key.ours, oursVotes, referenceVotes: count('reference'), ties: count('tie'), need, result: oursVotes >= need ? 'PASS' : 'FAIL', judges: perJudge };
}

function main() {
  const { values } = parseArgs({
    options: { answers: { type: 'string' }, keys: { type: 'string', default: 'test-results/ab/keys' }, out: { type: 'string' }, judges: { type: 'string', default: '3' }, need: { type: 'string', default: '2' } },
    strict: true,
  });
  if (!values.answers) fail('Usage: node scripts/critic/score-ab.mjs --answers <answers.json> [--keys <dir|key.json>] [--out <result.json>] [--judges 3] [--need 2]');
  const judgeCount = Number(values.judges);
  const need = Number(values.need);
  if (!Number.isInteger(judgeCount) || !Number.isInteger(need) || need < 1 || need > judgeCount) fail('--judges and --need must be integers with 1 <= need <= judges');
  const keys = loadKeys(resolve(values.keys));
  const answers = loadAnswers(resolve(values.answers));
  if (answers.size === 0) fail('The answers file has no pairs.');

  const pairs = [];
  for (const [pair, list] of answers) {
    const key = keys.get(pair);
    if (!key) fail(`No key for ${pair} in ${values.keys}`);
    try {
      pairs.push(scorePair(key, list, judgeCount, need));
    } catch (err) {
      fail(err.message);
    }
  }
  const passed = pairs.filter((p) => p.result === 'PASS').length;
  const summary = { pairs, passed, failed: pairs.length - passed, result: passed === pairs.length ? 'PASS' : 'FAIL', rule: `at least ${need} of ${judgeCount} judges prefer ours` };
  for (const p of pairs) console.log(`${p.pair}: ${p.result}  ours ${p.oursVotes}, reference ${p.referenceVotes}, tie ${p.ties}  (ours was ${p.oursSide})`);
  console.log(`Overall: ${summary.result} (${passed}/${pairs.length} pairs; rule: ${summary.rule})`);
  if (values.out) writeFileSync(resolve(values.out), JSON.stringify(summary, null, 2) + '\n');
  process.exit(summary.result === 'PASS' ? 0 : 1);
}

main();
