const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const core = require('../../browser/cbc-stats.user.js');

const sha = (s) => crypto.createHash('sha256').update(s).digest('hex');

test('sha256Hex matches node crypto', async () => {
  assert.equal(await core.sha256Hex('Correct!'), sha('Correct!'));
});

test('parseTimestamp assumes UTC when no offset', () => {
  assert.equal(core.parseTimestamp('2026-01-01T00:00:00').toISOString(), '2026-01-01T00:00:00.000Z');
  assert.equal(core.parseTimestamp('2026-01-01T00:00:00Z').toISOString(), '2026-01-01T00:00:00.000Z');
  assert.equal(core.parseTimestamp('2026-01-01T01:00:00+01:00').toISOString(), '2026-01-01T00:00:00.000Z');
  assert.throws(() => core.parseTimestamp('nope'));
});

const rec = (task, at, response, answer) => core.toRecord({ task, at, response, answer });

test('completionTimestamp picks the earliest hash match', async () => {
  core.SUCCESS_HASHES_BY_YEAR[2026].task0 = sha('ok');
  const recs = [
    await rec('task0', '2026-01-03T00:00:00Z', 'ok'),
    await rec('task0', '2026-01-02T00:00:00Z', 'ok'),
    await rec('task0', '2026-01-01T00:00:00Z', 'nope'),
  ];
  const t = core.completionTimestamp('task0', recs, 2026);
  assert.equal(t.toISOString(), '2026-01-02T00:00:00.000Z');
  assert.equal(core.completionTimestamp('task0', [recs[2]], 2026), null);
});

test('analyzeSubmissions adds the next task and times the work', async () => {
  core.SUCCESS_HASHES_BY_YEAR[2026].task0 = sha('ok');
  const recs = [
    await rec('task0', '2026-01-01T00:00:00Z', 'bad'),
    await rec('task0', '2026-01-01T02:00:00Z', 'ok'),
  ];
  const now = new Date('2026-01-01T05:00:00Z');
  const data = core.analyzeSubmissions(recs, 2026, now);
  assert.deepEqual(Object.keys(data).sort(), ['task0', 'task1']);
  assert.equal(data.task0.time_spent_hours, 2);
  assert.equal(data.task1.time_spent_hours, 3);
  assert.equal(data.task0.passed, true);
  assert.equal(data.task1.passed, false);
});

test('privacy: answers and response text never survive toRecord', async () => {
  const r = await rec('task0', '2026-01-01T00:00:00Z', 'SECRET-RESPONSE-TEXT', 'SECRET-ANSWER');
  assert.deepEqual(Object.keys(r).sort(), ['at', 'digest', 'failedMsg', 'task']);
  assert.ok(!JSON.stringify(r).includes('SECRET'));
});

test('privacy: analysis and export contain only aggregate stats', async () => {
  const recs = [await rec('task0', '2026-01-01T00:00:00Z', 'SECRET-RESPONSE-TEXT', 'SECRET-ANSWER')];
  const data = core.analyzeSubmissions(recs, 2026, new Date('2026-01-01T01:00:00Z'));
  const exported = core.buildExport(recs, data, 2026);
  for (const out of [JSON.stringify(data), JSON.stringify(exported)]) assert.ok(!out.includes('SECRET'));
  assert.ok(!('submissions' in data.task0));
  assert.ok(!('submission_timeline' in exported));
  assert.deepEqual(Object.keys(exported.task_statistics.task0).sort(),
    ['completed_at', 'count', 'first_at', 'last_at', 'passed', 'time_spent_hours']);
});

test('task ordering handles variants', () => {
  const names = ['Task 5', 'Task b1', 'Task 6b', 'Task 0', 'Task a2', 'Task 6a', 'Task a1'];
  assert.deepEqual([...names].sort(core.compareTasks),
    ['Task 0', 'Task a1', 'Task a2', 'Task b1', 'Task 5', 'Task 6a', 'Task 6b']);
});

test('board coordinates', () => {
  assert.deepEqual(core.boardsForYear(2020).slice(0, 3), [[1, 0, 'Participants'], [2, 0, 'Task 1'], [2, 1, 'Task 2']]);
  assert.deepEqual(core.boardsForYear(2026).slice(0, 3), [[1, 0, 'Participants'], [3, 0, 'Task 0'], [4, 0, 'Task 1']]);
});

test('leaderboard analysis', () => {
  const p = core.analyzeParticipants([['A', '1,200'], ['B', 3], ['C', 'n/a'], ['D']]);
  assert.equal(p.total_participants, 1203);
  const boards = { Participants: [], 'Task 0': [['A', '5', '2', 'x']] };
  const r2026 = core.analyzeTaskSolves(boards, 2026)['Task 0'];
  assert.equal(r2026.total_solvers, 5);
  assert.equal(r2026.total_scorers, 2);
  const r2020 = core.analyzeTaskSolves(boards, 2020)['Task 0'];
  assert.equal(r2020.total_solvers, 2);
  assert.equal(r2020.total_scorers, 5);
  const rates = core.calculateSolveRates(200, { 'Task 0': { total_solvers: 50, total_scorers: 100 } });
  assert.equal(rates['Task 0'].solve_rate_percent, 25);
  assert.equal(rates['Task 0'].total_scorers, 100);
  assert.equal(rates['Task 0'].scorer_rate_percent, 50);
  assert.deepEqual([25, 2, 1.99].map(core.solveRateColor), ['good', 'warn', 'bad']);
});

test('fetchAllSubmissions reports a logged-out session', async () => {
  globalThis.fetch = async () => ({ ok: true, text: async () => '<html>login</html>' });
  await assert.rejects(core.fetchAllSubmissions(), core.NotLoggedInError);
});

test('fetchAllSubmissions paginates with same-origin credentials', async () => {
  const calls = [];
  globalThis.fetch = async (url, opts) => {
    calls.push([url, opts.credentials]);
    const n = url === '/my-submissions/' ? 1 : parseInt(url.split('/').pop(), 10);
    return { ok: true, text: async () => JSON.stringify({
      submissions: [{ task: 'task0', at: `2026-01-0${n}T00:00:00Z`, response: 'SECRET', answer: 'SECRET' }],
      total_count: 2, per_page: 1, next: n < 2 }) };
  };
  const subs = await core.fetchAllSubmissions();
  assert.equal(subs.length, 2);
  assert.ok(!JSON.stringify(subs).includes('SECRET'));
  assert.ok(calls.every(([url]) => url.startsWith('/'))); // same-origin only
  assert.deepEqual(calls, [['/my-submissions/', 'same-origin'], ['/my-submissions/2', 'same-origin']]);
});

test('page bookmark is short enough for phone browsers and is valid code', () => {
  const page = require('node:fs').readFileSync(require('node:path').join(__dirname, '../../docs/index.html'), 'utf8');
  const href = /id="bm" href="([^"]*)"/.exec(page)[1].replace(/&amp;/g, '&').replace(/&quot;/g, '"');
  assert.ok(href.startsWith('javascript:'));
  assert.ok(href.length <= 16000, `bookmark is ${href.length} characters`); // a phone cut one at 20,000
  assert.doesNotThrow(() => new Function(decodeURIComponent(href.slice('javascript:'.length))));
});

test('phone bookmark is a short valid loader for the hosted copy of the script', () => {
  const fs = require('node:fs'), path = require('node:path');
  const docs = path.join(__dirname, '../../docs');
  const page = fs.readFileSync(path.join(docs, 'index.html'), 'utf8');
  const code = /<textarea id="code"[^>]*>([^<]*)<\/textarea>/.exec(page)[1].replace(/&amp;/g, '&');
  assert.ok(code.startsWith('javascript:') && code.endsWith(')()'));
  assert.ok(code.length <= 700, `phone bookmark is ${code.length} characters`); // phones cut long bookmarks off
  const js = decodeURIComponent(code.slice('javascript:'.length));
  assert.doesNotThrow(() => new Function(js));
  assert.ok(js.includes('https://codebendercate.github.io/cbc-scraper-remixed/cbc-stats.js'));
  // The hosted copy is the script with non-ASCII characters written as \\uXXXX escapes.
  const hosted = fs.readFileSync(path.join(docs, 'cbc-stats.js'), 'utf8');
  assert.ok(!/[^\x00-\x7f]/.test(hosted));
  assert.equal(hosted, fs.readFileSync(path.join(__dirname, '../../browser/cbc-stats.user.js'), 'utf8')
    .replace(/[^\x00-\x7f]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`));
});
