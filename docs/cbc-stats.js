// ==UserScript==
// @name         NSA Codebreaker Stats
// @namespace    https://github.com/CodebenderCate/cbc-scraper-remixed
// @version      0.1.0
// @description  Submission and leaderboard stats for whoever is logged into nsa-codebreaker.org. No login prompts; nothing leaves your browser.
// @match        https://nsa-codebreaker.org/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==

// Runs on nsa-codebreaker.org itself, so requests carry the session you are already
// logged in with. No email or password is ever read, typed or stored.
// Port of scrape_submissions.py / scrape_leaderboards.py.
//
// Privacy: submitted answers and response text are reduced to a one-way SHA-256 digest
// the moment each page is fetched. They are never displayed, kept, exported or sent
// anywhere; the script only makes same-origin requests. Only counts, pass/fail and
// timing are shown. The success digests below are hashes of the site's success
// message and cannot be turned back into any answer, hint or task content.

(function (root) {
  'use strict';

  /* ------------------------------------------------------------------ data */

  // SHA-256 of the exact response text returned for a successful submission.
  const SUCCESS_HASHES_BY_YEAR = {
    2025: {
      task0: '4210a265099e340d98e4b3d04e883245cde32999133c83f3af2931dcc5c440c3',
      task1: '7e08cced5248f6d7f49d15ab6d410c1acf0aac1a04d5c1345e558b0ed0e86c42',
      task2: '6f6ea131f6c4a001614adb60fe208e54b1da6dcd4aeef850cf4645dcc3ad0832',
      task3: '537f4e3753b644d6d682dd43176841d957f970452a65897f72e486a17df3971d',
      task4: 'c3a7e5b47da78cf8b07b6364f1a79fab02c1d5a6d35f36e04659a2157681af33',
      task5: '6fa5737d513388d1e067927248ee33f0bef6f5909e3c56d72a0f1054e0a88f24',
      task6: 'cac8981e08fe56e8b30807e24d5d08d0fab3beea9ef8538e42f036ced3e5052e',
    },
    2026: {
      task0: 'c187208a3f802091a9644693232bb1d0fc17d4bc56f3f2bf0889540e9aec016d',
      task1: '783b0a6da87dfa968a9b16b67dc065e39b96bda10da87464933cb91126281661',
      task2: '994b2794914063eb6275f3302c6037079517a5ba7759d47106d32a34f9cc6653',
      task3: 'd021f80719def7f29e468373039e9d89cc83929dcf30865855a5fcfbb24acc9e',
      task4: 'e64a1ac613e4b0b6ef895828558b1fcef2df7f63608d0f7ecb30b2e9241e8888',
      task5: 'e7adfd46116738ca7b09982ab254ef66559743c7ec3c6bc068cb031797e61f75',
      task6: '67a275eab3056f672c059ca894093d8159e1e6ab3a9d550f0383c495d833b9da',
      task7: '2acee304937ac154c7d5388460a80d072643c7f4ee63125d09150f966015bf64',
      task8: 'fc06b0b5eee74903ef6368cede025960ec01f66a636120f101d74fc506742b0e',
    },
  };
  const LAST_TASK_BY_YEAR = { 2025: 7, 2026: 8 };
  const CURRENT_YEAR = 2026;

  const nums = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => from + i);
  const tasks = (list) => list.map((t) => `Task ${t}`);
  const YEAR_TASKS = {
    2018: tasks(nums(0, 7)),
    2019: tasks([1, 2, 3, 4, 5, '6a', '6b', 7]),
    2020: tasks(nums(1, 9)),
    2021: tasks(nums(0, 10)),
    2022: tasks([0, 'a1', 'a2', 'b1', 'b2', 5, 6, 7, 8, 9]),
    2023: tasks(nums(0, 9)),
    2024: tasks(nums(0, 7)),
    2025: tasks(nums(0, 7)),
    2026: tasks(nums(0, 8)),
  };

  /* ------------------------------------------------------------ submissions */

  class NotLoggedInError extends Error {}

  const taskNumber = (name) => parseInt(String(name).replace('task', ''), 10);

  // Timestamps without an offset are UTC on the Codebreaker API.
  function parseTimestamp(value) {
    let s = String(value).trim().replace(' ', 'T');
    if (!/(Z|[+-]\d\d:?\d\d)$/i.test(s)) s += 'Z';
    const d = new Date(s);
    if (Number.isNaN(d.getTime())) throw new Error(`Unparseable timestamp: ${value}`);
    return d;
  }

  async function sha256Hex(text) {
    const buf = await root.crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    return Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, '0')).join('');
  }

  // Reduce a raw submission to what the stats need. The answer and response text are
  // hashed here and dropped, so nothing sensitive survives past this function.
  async function toRecord(sub) {
    const response = typeof sub.response === 'string' ? sub.response : '';
    return {
      task: sub.task,
      at: sub.at,
      digest: response ? await sha256Hex(response) : null,
      failedMsg: response.includes("It didn't work."), // only for the 2025 final task
    };
  }

  function completionTimestamp(taskName, records, year = CURRENT_YEAR) {
    if (year === 2025 && taskName === 'task7') {
      // The 2025 final-task response hash was never recorded.
      if (!records.length) return null;
      const latest = records.reduce((a, b) => (parseTimestamp(b.at) > parseTimestamp(a.at) ? b : a));
      return latest.digest && !latest.failedMsg ? parseTimestamp(latest.at) : null;
    }
    const wanted = (SUCCESS_HASHES_BY_YEAR[year] || {})[taskName];
    if (!wanted) return null;
    let best = null;
    for (const r of records) {
      if (r.digest !== wanted) continue;
      const t = parseTimestamp(r.at);
      if (!best || t < best) best = t;
    }
    return best;
  }

  // Takes records from toRecord(); the result holds only counts, pass/fail and timing.
  function analyzeSubmissions(records, year = CURRENT_YEAR, now = new Date()) {
    if (!records.length) return {};
    const data = {};
    const byTask = {};
    for (const rec of records) {
      const d = (data[rec.task] ||= { count: 0, first_at: null, last_at: null, time_spent_hours: 0 });
      (byTask[rec.task] ||= []).push(rec);
      const t = parseTimestamp(rec.at);
      d.count += 1;
      if (!d.first_at || t < d.first_at) d.first_at = t;
      if (!d.last_at || t > d.last_at) d.last_at = t;
    }

    const names = Object.keys(data).sort((a, b) => taskNumber(a) - taskNumber(b));
    let latest = names[names.length - 1];

    for (const name of names) {
      data[name].completed_at = completionTimestamp(name, byTask[name], year);
      data[name].passed = data[name].completed_at !== null;
    }

    // If the latest task was passed, add the next one even with no submissions yet.
    if (latest && data[latest].passed) {
      const next = `task${taskNumber(latest) + 1}`;
      if (taskNumber(latest) < LAST_TASK_BY_YEAR[year] && !data[next]) {
        data[next] = {
          count: 0, first_at: data[latest].completed_at, last_at: data[latest].completed_at,
          completed_at: null, time_spent_hours: 0, passed: false,
        };
        names.push(next);
        latest = next;
      }
    }

    names.forEach((name, i) => {
      const d = data[name];
      const prev = i > 0 ? data[names[i - 1]].completed_at : null;
      const start = prev || d.first_at;
      const end = d.completed_at || (name === latest ? now : d.last_at);
      if (start && end) {
        d.time_spent_hours = Math.round((Math.max(0, end - start) / 3.6e6) * 100) / 100;
      }
    });
    return data;
  }

  // Same-origin fetch: the browser attaches the logged-in session automatically.
  async function getJson(url) {
    let res;
    try {
      res = await fetch(url, { credentials: 'same-origin' });
    } catch (_) {
      throw new Error(`Could not reach ${url}. Check your connection and that you are logged in.`);
    }
    if (!res.ok) throw new Error(`HTTP ${res.status} from ${url}`);
    const text = await res.text();
    try {
      return JSON.parse(text);
    } catch (_) {
      throw new NotLoggedInError('Could not read your submissions. Log in to nsa-codebreaker.org in this tab, then try again.');
    }
  }

  async function fetchAllSubmissions(onProgress = () => {}) {
    // Trailing slash matters: the bare path redirects to an http:// URL, which the
    // browser blocks as mixed content.
    const base = '/my-submissions/';
    let page = await getJson(base);
    if (!page || typeof page !== 'object' || !Array.isArray(page.submissions)) {
      throw new NotLoggedInError('Unexpected response. Log in to nsa-codebreaker.org in this tab, then try again.');
    }
    const all = await Promise.all(page.submissions.map(toRecord));
    const totalPages = Math.ceil((page.total_count || 0) / (page.per_page || 10));
    onProgress(1, totalPages);
    for (let n = 2; page.next && n <= totalPages; n++) {
      page = await getJson(`${base}${n}`);
      all.push(...(await Promise.all((page.submissions || []).map(toRecord))));
      onProgress(n, totalPages);
    }
    return all;
  }

  // Aggregate-only export: per-task counts, pass/fail and timing. No answers, no
  // response text, and no per-submission timeline.
  function buildExport(records, taskData, year = CURRENT_YEAR) {
    const iso = (d) => (d ? d.toISOString() : null);
    const stats = {};
    for (const [task, d] of Object.entries(taskData)) {
      stats[task] = {
        count: d.count, passed: d.passed, time_spent_hours: d.time_spent_hours,
        first_at: iso(d.first_at), last_at: iso(d.last_at), completed_at: iso(d.completed_at),
      };
    }
    return { schema_version: 3, year, total_submissions: records.length, task_statistics: stats };
  }

  /* ------------------------------------------------------------ leaderboard */

  function taskSortKey(name) {
    const part = name.replace('Task ', '');
    let m;
    if (/^\d+$/.test(part)) return [parseInt(part, 10), '', 0];
    if ((m = /^(\d+)([a-z])$/.exec(part))) return [parseInt(m[1], 10), m[2], 0];
    if ((m = /^([a-z])(\d+)$/.exec(part))) return [0, m[1], parseInt(m[2], 10)];
    return [999, part, 0];
  }

  function compareTasks(a, b) {
    const ka = taskSortKey(a), kb = taskSortKey(b);
    return ka[0] - kb[0] || (ka[1] < kb[1] ? -1 : ka[1] > kb[1] ? 1 : 0) || ka[2] - kb[2];
  }

  const parseCount = (v) => {
    const n = typeof v === 'string' ? parseInt(v.replace(/,/g, ''), 10) : Math.trunc(Number(v));
    if (Number.isNaN(n)) throw new TypeError('not a number');
    return n;
  };

  function boardsForYear(year) {
    const names = YEAR_TASKS[year];
    const board = [[1, 0, 'Participants']];
    names.forEach((name, i) => board.push(year <= 2021 ? [2, i, name] : [3 + i, 0, name]));
    return board;
  }

  function analyzeParticipants(rows) {
    let total = 0;
    const bySchool = [];
    for (const row of rows || []) {
      if (row.length < 2) continue;
      try {
        const n = parseCount(row[1]);
        total += n;
        bySchool.push({ school: row[0], participants: n });
      } catch (_) { /* skip malformed row */ }
    }
    return { total_participants: total, by_school: bySchool };
  }

  function analyzeTaskSolves(scraped, year = CURRENT_YEAR) {
    const solversCol = year >= 2022 ? 1 : 2;
    const scorersCol = year >= 2022 ? 2 : 1;
    const minCol = Math.max(solversCol, scorersCol);
    const out = {};
    for (const [name, rows] of Object.entries(scraped)) {
      if (!name.startsWith('Task')) continue;
      let totalSolvers = 0, totalScorers = 0;
      const schools = [];
      for (const row of rows) {
        if (row.length <= minCol) continue;
        let solvers, scorers;
        try { solvers = parseCount(row[solversCol]); } catch (_) { solvers = 0; }
        try { scorers = parseCount(row[scorersCol]); } catch (_) { scorers = 0; }
        if (solvers > 0 || scorers > 0) {
          totalSolvers += solvers; totalScorers += scorers;
          schools.push({ school: row[0], solvers, scorers });
        }
      }
      out[name] = { total_solvers: totalSolvers, total_scorers: totalScorers, schools };
    }
    return out;
  }

  function calculateSolveRates(participants, taskStats) {
    const out = {};
    for (const [name, s] of Object.entries(taskStats)) {
      const rate = participants > 0 ? (s.total_solvers / participants) * 100 : 0;
      const scorerRate = participants > 0 ? ((s.total_scorers || 0) / participants) * 100 : 0;
      out[name] = {
        total_solvers: s.total_solvers, total_scorers: s.total_scorers || 0,
        total_participants: participants,
        solve_rate_percent: Math.round(rate * 100) / 100,
        scorer_rate_percent: Math.round(scorerRate * 100) / 100,
      };
    }
    return out;
  }

  const solveRateColor = (r) => (r >= 25 ? 'good' : r >= 2 ? 'warn' : 'bad');

  async function fetchLeaderboard(year, onProgress = () => {}) {
    const page = await fetch('/leaderboard', { credentials: 'same-origin' });
    if (!page.ok) throw new Error(`HTTP ${page.status} from /leaderboard`);
    const html = await page.text();
    const m = /xhr\.setRequestHeader\(["']X-CSRFToken["']\s*,\s*["']([^"']+)["']\)/.exec(html);
    if (!m) throw new Error('No CSRF token found on the leaderboard page.');

    const boards = boardsForYear(year);
    const scraped = {};
    let done = 0;
    await Promise.all(boards.map(async ([x, y, name]) => {
      const url = year === CURRENT_YEAR ? `/data/board/${x}/${y}` : `/data/histboard/${year}/${x}/${y}`;
      const res = await fetch(url, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'X-CSRFToken': m[1], 'X-Requested-With': 'XMLHttpRequest', Accept: 'application/json' },
        body: new URLSearchParams({ draw: 1, start: 0, length: -1 }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status} fetching ${name}`);
      const json = await res.json();
      if (!json || !Array.isArray(json.data)) throw new Error(`Bad data for ${name}`);
      scraped[name] = json.data;
      onProgress(++done, boards.length);
    }));

    const participants = analyzeParticipants(scraped.Participants);
    const taskStats = analyzeTaskSolves(scraped, year);
    return {
      year, participants_analysis: participants, task_statistics: taskStats,
      solve_rates: calculateSolveRates(participants.total_participants, taskStats),
    };
  }

  const api = {
    SUCCESS_HASHES_BY_YEAR, YEAR_TASKS, CURRENT_YEAR,
    taskNumber, parseTimestamp, sha256Hex, toRecord, completionTimestamp, analyzeSubmissions,
    fetchAllSubmissions, buildExport, NotLoggedInError,
    taskSortKey, compareTasks, boardsForYear, analyzeParticipants, analyzeTaskSolves,
    calculateSolveRates, solveRateColor, fetchLeaderboard,
  };

  /* --------------------------------------------------------------------- UI */

  // The view is built from the site's own Bootstrap 3 markup (navbar item, panel,
  // table, btn, alert), so it inherits the same fonts, colors and layout as the pages.

  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v);
    }
    for (const kid of kids.flat()) el.append(kid instanceof Node ? kid : String(kid));
    return el;
  }

  function initUI() {
    if (document.getElementById('cbc-stats-view')) return;
    const navList = document.querySelector('ul.nav.navbar-nav:not(.navbar-right)');
    const pageContainer = document.querySelector('body > .container');
    if (!navList || !pageContainer) return; // not a regular site page

    let tab = 'submissions';
    let lastExport = null;

    const heading = h('div', { class: 'panel-heading' });
    const alertBox = h('div', { class: 'alert alert-info', role: 'status' });
    const results = h('div');
    const yearSel = h('select', { class: 'form-control input-sm', style: 'width:auto;display:inline-block' },
      ...Object.keys(YEAR_TASKS).reverse().map((y) => h('option', { value: y }, y)));
    const runBtn = h('button', { type: 'button', class: 'btn btn-primary btn-sm', onclick: () => run() }, 'Load');
    const dlBtn = h('button', { type: 'button', class: 'btn btn-default btn-sm', onclick: () => download() }, 'Download JSON');
    const tabs = {};
    const tabList = h('ul', { class: 'nav nav-tabs', style: 'margin-bottom:15px' });
    for (const [key, label] of [['submissions', 'My Submissions'], ['leaderboard', 'Leaderboard Stats']]) {
      const a = h('a', { href: '#', onclick: (e) => { e.preventDefault(); setTab(key); } }, label);
      tabs[key] = h('li', {}, a);
      tabList.append(tabs[key]);
    }
    const controls = h('p', {}, yearSel, ' ', runBtn, ' ', dlBtn);

    const view = h('div', { class: 'container', id: 'cbc-stats-view', hidden: '' },
      h('div', { class: 'row' },
        h('div', { class: 'col-md-10 col-md-offset-1' },
          h('div', { class: 'panel panel-default' }, heading,
            h('div', { class: 'panel-body' }, tabList, controls, alertBox, results)))));
    // Bootstrap's .btn / .form-control set `display`, which would override [hidden].
    document.head.append(h('style', {}, '#cbc-stats-view [hidden], #cbc-stats-view[hidden] { display: none !important; }'));
    pageContainer.after(view);

    const navItem = h('li', { id: 'cbc-stats-nav' },
      h('a', { href: '#cbc-stats', title: 'Stats', onclick: (e) => { e.preventDefault(); toggle(true); } }, 'Stats'));
    navList.append(navItem);

    function toggle(show) {
      view.hidden = !show;
      pageContainer.hidden = show;
      navList.querySelectorAll('li.active').forEach((li) => li.classList.remove('active'));
      if (show) navItem.classList.add('active');
      if (show) setTab(tab);
    }

    function notice(kind, text) {
      alertBox.className = `alert alert-${kind}`;
      alertBox.textContent = text;
    }

    function setTab(t) {
      tab = t;
      for (const [k, li] of Object.entries(tabs)) li.className = k === t ? 'active' : '';
      heading.textContent = t === 'submissions' ? 'My Submission Statistics' : 'Leaderboard Statistics';
      yearSel.hidden = t !== 'leaderboard';
      dlBtn.hidden = true;
      runBtn.textContent = 'Load';
      results.replaceChildren();
      notice('info', t === 'submissions'
        ? 'Shows attempt counts, pass status and time per task for the account logged in on this page. '
          + 'Answers and responses are never displayed or saved.'
        : 'Pick a year to see public solve rates per task.');
    }

    function table(headers, rows, totalRow) {
      const thead = h('thead', {}, h('tr', {}, headers.map((x, i) => h('th', { class: i ? 'text-right' : '' }, x))));
      const tbody = h('tbody', {});
      rows.forEach((r) => tbody.append(h('tr', {}, r.map((c, i) => (c instanceof Node ? c
        : h('td', { class: i ? 'text-right' : '' }, c))))));
      if (totalRow) {
        tbody.append(h('tr', {}, totalRow.map((c, i) => h('td', { class: i ? 'text-right' : '' }, h('strong', {}, c)))));
      }
      return h('table', { class: 'table table-striped table-condensed' }, thead, tbody);
    }

    function download() {
      if (!lastExport) return;
      const blob = new Blob([JSON.stringify(lastExport, null, 2)], { type: 'application/json' });
      const a = h('a', { href: URL.createObjectURL(blob), download: `submission_stats_${CURRENT_YEAR}.json` });
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }

    async function run() {
      runBtn.disabled = true;
      notice('info', 'Loading\u2026');
      results.replaceChildren();
      dlBtn.hidden = true;
      try {
        if (tab === 'submissions') {
          const recs = await fetchAllSubmissions((n, total) => notice('info', `Loading page ${n} of ${total}\u2026`));
          if (!recs.length) { notice('warning', 'No submissions found for this account.'); return; }
          const data = analyzeSubmissions(recs, CURRENT_YEAR);
          const names = Object.keys(data).sort((a, b) => taskNumber(a) - taskNumber(b));
          let attempts = 0, hours = 0;
          const rows = names.map((n) => {
            const d = data[n];
            attempts += d.count; hours += d.time_spent_hours;
            return [`Task ${taskNumber(n)}`, String(d.count),
              h('td', { class: `text-right ${d.passed ? 'text-success' : 'text-muted'}` }, d.passed ? 'Yes' : 'No'),
              d.time_spent_hours > 0 ? `${d.time_spent_hours.toFixed(2)}h` : '0h'];
          });
          results.append(table(['Task', 'Attempts', 'Passed', 'Time Spent'], rows,
            ['TOTAL', String(attempts), '', `${hours.toFixed(2)}h`]));
          notice('success', `${recs.length} submissions \u00b7 ${hours.toFixed(2)} hours (${(hours / 24).toFixed(1)} days) since start`);
          lastExport = buildExport(recs, data, CURRENT_YEAR);
          dlBtn.hidden = false;
        } else {
          const year = parseInt(yearSel.value, 10);
          const r = await fetchLeaderboard(year, (n, total) => notice('info', `Loading board ${n} of ${total}\u2026`));
          const colorMap = { good: 'text-success', warn: 'text-warning', bad: 'text-danger' };
          const rows = Object.entries(r.solve_rates).sort(([a], [b]) => compareTasks(a, b)).map(([name, s]) => {
            const cls = colorMap[solveRateColor(s.solve_rate_percent)];
            const sCls = colorMap[solveRateColor(s.scorer_rate_percent)];
            return [name,
              h('td', { class: `text-right ${cls}` }, s.total_solvers.toLocaleString()),
              h('td', { class: `text-right ${cls}` }, `${s.solve_rate_percent.toFixed(2)}%`),
              h('td', { class: `text-right ${sCls}` }, (s.total_scorers || 0).toLocaleString()),
              h('td', { class: `text-right ${sCls}` }, `${(s.scorer_rate_percent || 0).toFixed(2)}%`)];
          });
          results.append(table(['Task', 'Solvers', 'Solve Rate', 'Scorers', 'Scorer Rate'], rows));
          notice('success', `${year}: ${r.participants_analysis.total_participants.toLocaleString()} participants \u00b7 `
            + `${r.participants_analysis.by_school.length.toLocaleString()} schools`);
        }
      } catch (e) {
        notice('danger', e instanceof NotLoggedInError ? e.message : `Failed: ${e.message}`);
      } finally {
        runBtn.disabled = false;
        runBtn.textContent = 'Reload';
      }
    }

    // Any other nav link navigates normally; just make sure our view is not left active.
    navList.addEventListener('click', (e) => { if (!navItem.contains(e.target)) toggle(false); });

    // Bookmarklet launch: open the Stats view and load right away.
    if (root.__CBC_AUTORUN__ === true) { toggle(true); run(); }
  }

  if (typeof module === 'object' && module.exports) module.exports = api;
  // viewer.html embeds this logic and sets the flag; never expose it on the live site.
  if (root.__CBC_VIEWER__ === true) root.CbcStats = api;
  if (typeof document !== 'undefined') initUI();
})(typeof globalThis !== 'undefined' ? globalThis : this);
