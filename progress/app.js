// Renders progress/data.json and build.json. All data goes in through textContent, never innerHTML.
(function () {
  'use strict';

  var STATUS_LABEL = { 'not-started': 'Not started', 'in-progress': 'In progress', done: 'Done', blocked: 'Blocked' };
  var TASK_COLUMNS = [
    ['pending', 'Pending'],
    ['in-progress', 'In progress'],
    ['testing', 'Testing'],
    ['done', 'Done'],
    ['failed', 'Failed'],
  ];
  var VIEWPORT_ORDER = ['desktop-1080', 'desktop-720', 'iphone-14-landscape', 'pixel-7-landscape', 'iphone-14-portrait'];
  var TEST_KINDS = [
    ['unit', 'Unit tests (Vitest)'],
    ['e2e', 'End-to-end (Playwright)'],
    ['perf', 'Performance'],
    ['load', 'Load and download size'],
  ];
  var CI_WORKFLOW_NAME = 'CI and deploy';

  function el(tag, attrs) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        if (key === 'class') node.className = attrs[key];
        else if (key === 'text') node.textContent = attrs[key];
        else node.setAttribute(key, attrs[key]);
      });
    }
    for (var i = 2; i < arguments.length; i++) {
      var child = arguments[i];
      if (child === null || child === undefined || child === false) continue;
      node.appendChild(typeof child === 'string' ? document.createTextNode(child) : child);
    }
    return node;
  }
  function link(href, text) {
    return el('a', { href: href, text: text });
  }
  function pill(kind, text) {
    return el('span', { class: 'pill ' + kind, text: text });
  }
  function slot(sectionId) {
    var node = document.querySelector('#' + sectionId + ' [data-slot]');
    node.textContent = '';
    return node;
  }
  function shortId(taskId) {
    return taskId.replace(/^task-\d{8}-/, '');
  }
  function taskNumber(taskId) {
    var m = /-(\d+)$/.exec(taskId || '');
    return m ? Number(m[1]) : 0;
  }
  function evidenceHref(repo, path) {
    if (!path) return null;
    if (/\/$/.test(path)) return repo.url + '/tree/master/progress/' + path.replace(/\/$/, '');
    return path;
  }
  function fetchJson(url, timeoutMs) {
    var controller = new AbortController();
    var timer = setTimeout(function () {
      controller.abort();
    }, timeoutMs || 8000);
    return fetch(url, { signal: controller.signal, cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) throw new Error(url + ' returned HTTP ' + res.status);
        return res.json();
      })
      .finally(function () {
        clearTimeout(timer);
      });
  }
  function formatDate(iso) {
    if (!iso) return 'unknown';
    var d = new Date(iso);
    return isNaN(d.getTime()) ? iso : d.toISOString().replace('T', ' ').replace(/\.\d+Z$/, ' UTC');
  }
  function empty(text) {
    return el('p', { class: 'muted', text: text });
  }

  // ------------------------------------------------------------ latest build
  function renderBuild(data, build) {
    var out = slot('build');
    var metaSha = (document.querySelector('meta[name="commit"]') || {}).content || '';
    var sha = build && build.sha ? build.sha : /^[0-9a-f]{7,40}$/.test(metaSha) ? metaSha : '';
    var facts = el('dl', { class: 'facts' });
    function fact(label, node) {
      facts.appendChild(el('dt', { text: label }));
      facts.appendChild(el('dd', null, node));
    }
    if (sha) {
      fact('Commit', el('span', null, el('code', { class: 'sha', 'data-testid': 'commit-sha', text: sha }), ' ', link(data.repo.url + '/commit/' + sha, 'view on GitHub')));
    } else {
      fact('Commit', 'Unknown. This copy was not built from a git checkout.');
    }
    if (build && build.subject) fact('Message', build.subject);
    if (build && build.date) fact('Committed', formatDate(build.date));
    if (build && build.builtAt) fact('Built', formatDate(build.builtAt) + (build.dirty ? ' (local build with uncommitted changes)' : ''));
    var ci = el('span', { 'data-testid': 'ci-status', text: 'checking...' });
    fact('CI status', ci);
    fact(
      'Links',
      el('span', null, link(data.repo.pagesUrl, 'Play the game'), ' · ', link(data.repo.actionsUrl, 'CI and deploy runs'), ' · ', link(data.repo.url, 'Repository')),
    );
    out.appendChild(el('div', { class: 'panel' }, facts));
    if (!build) out.appendChild(empty('build.json is missing (run npm run build, or open the deployed page), so the commit message and recent commits are not shown.'));
    if (build && build.commits && build.commits.length) {
      var list = el('ul', { class: 'plain' });
      build.commits.forEach(function (c) {
        list.appendChild(el('li', null, el('code', { text: c.sha.slice(0, 7) }), ' ' + c.subject + ' ', el('span', { class: 'muted', text: '(' + formatDate(c.date) + ')' })));
      });
      out.appendChild(el('details', null, el('summary', { text: 'Recent commits (' + build.commits.length + ')' }), list));
    }
    showCiStatus(data, build, sha, ci);
  }
  function showCiStatus(data, build, sha, node) {
    var fallback = function (why) {
      node.textContent = '';
      node.appendChild(document.createTextNode(why + ' '));
      node.appendChild(link(build && build.runUrl ? build.runUrl : data.repo.actionsUrl, build && build.runUrl ? 'open the run for this build' : 'open the runs list'));
    };
    if (!sha || (build && build.dirty)) return fallback('No pushed commit to look up.');
    var api = data.repo.url.replace('https://github.com/', 'https://api.github.com/repos/') + '/actions/runs?per_page=10&head_sha=' + encodeURIComponent(sha);
    fetchJson(api, 6000)
      .then(function (res) {
        var runs = (res.workflow_runs || []).filter(function (r) {
          return r.name === CI_WORKFLOW_NAME;
        });
        if (!runs.length) return fallback('No run found for this commit yet.');
        var run = runs[0];
        var state = run.status === 'completed' ? run.conclusion : run.status;
        node.textContent = '';
        node.appendChild(pill(String(state), String(state).replace(/_/g, ' ')));
        node.appendChild(document.createTextNode(' '));
        node.appendChild(link(run.html_url, 'run #' + run.run_number));
        node.appendChild(el('span', { class: 'muted', text: ' (status as of this page load)' }));
      })
      .catch(function () {
        fallback('Status not available from the browser.');
      });
  }

  // ------------------------------------------------------------ phase checklists
  function renderPhases(data) {
    var out = slot('phases');
    data.phases.forEach(function (phase) {
      var done = phase.criteria.filter(function (c) {
        return c.status === 'done';
      }).length;
      var total = phase.criteria.length;
      var card = el('div', { class: 'card' });
      card.appendChild(el('h3', { text: phase.name + ': ' + done + ' of ' + total + ' criteria done' }));
      var bar = el('div', { class: 'bar', role: 'img', 'aria-label': done + ' of ' + total + ' done' }, el('span', { style: 'width:' + (total ? (done / total) * 100 : 0) + '%' }));
      card.appendChild(bar);
      phase.criteria.forEach(function (c) {
        var item = el('div', { class: 'crit' });
        item.appendChild(el('div', { class: 'head' }, el('span', { class: 'id', text: c.id }), el('strong', { text: c.title }), pill(c.status, STATUS_LABEL[c.status] || c.status)));
        if (c.text) item.appendChild(el('p', { class: 'muted', text: c.text }));
        if (c.note) item.appendChild(el('p', { text: c.note }));
        if (c.evidence && c.evidence.length) {
          var ev = el('p', { class: 'muted' }, 'Evidence: ');
          c.evidence.forEach(function (path, i) {
            if (i) ev.appendChild(document.createTextNode(', '));
            ev.appendChild(link(evidenceHref(data.repo, path), path.split('/').pop()));
          });
          item.appendChild(ev);
        }
        card.appendChild(item);
      });
      out.appendChild(card);
    });
  }

  // ------------------------------------------------------------ task board
  function renderTasks(data) {
    var out = slot('tasks');
    var counts = TASK_COLUMNS.map(function (c) {
      return (data.taskCounts[c[0]] || 0) + ' ' + c[1].toLowerCase();
    }).join(', ');
    out.appendChild(el('p', { class: 'muted', text: data.tasks.length + ' tasks: ' + counts + '.' }));
    var board = el('div', { class: 'board' });
    TASK_COLUMNS.forEach(function (col) {
      var items = data.tasks.filter(function (t) {
        return t.folder === col[0];
      });
      var column = el('div', { class: 'panel', 'data-status': col[0] }, el('h3', { text: col[1] + ' (' + items.length + ')' }));
      if (!items.length) column.appendChild(empty('None.'));
      items.forEach(function (t) {
        var card = el('div', { class: 'task' });
        card.appendChild(el('div', null, el('span', { class: 'num', text: shortId(t.id) }), ' ', link(data.repo.url + '/blob/master/' + t.file, t.title)));
        card.appendChild(el('p', { text: 'Builder: ' + (t.builder || 'n/a') + ' · Critic: ' + (t.critic || 'n/a') }));
        if (t.judges && t.judges !== 'n/a') card.appendChild(el('p', { text: 'Judges: ' + t.judges }));
        if (!t.statusMatchesFolder) card.appendChild(el('p', { class: 'warnline', text: 'Status field says "' + t.statusField + '" but the file is in ' + t.folder + '/.' }));
        column.appendChild(card);
      });
      board.appendChild(column);
    });
    out.appendChild(board);
  }

  // ------------------------------------------------------------ screenshots
  function renderShots(data) {
    var out = slot('shots');
    if (!data.screenshots.length) return out.appendChild(empty('No screenshots yet.'));
    var screens = [];
    data.screenshots.forEach(function (s) {
      if (screens.indexOf(s.screen) < 0) screens.push(s.screen);
    });
    screens.forEach(function (screen) {
      var inScreen = data.screenshots.filter(function (s) {
        return s.screen === screen;
      });
      out.appendChild(el('h3', { text: 'Screen: ' + screen }));
      VIEWPORT_ORDER.concat(['unknown']).forEach(function (viewport) {
        var shots = inScreen.filter(function (s) {
          return s.viewport === viewport;
        });
        if (!shots.length) return;
        out.appendChild(el('h4', { text: viewport + ' (newest first)' }));
        var grid = el('ul', { class: 'shots' });
        shots.sort(function (a, b) {
          return taskNumber(b.task) - taskNumber(a.task);
        });
        shots.forEach(function (s) {
          var fig = el(
            'figure',
            null,
            el('a', { href: s.file }, el('img', { src: s.file, alt: s.alt, loading: 'lazy' })),
            el('figcaption', { text: shortId(s.task) + (s.caption ? ': ' + s.caption : '') }),
          );
          grid.appendChild(el('li', null, fig));
        });
        out.appendChild(grid);
      });
    });
  }

  // ------------------------------------------------------------ verdicts
  function renderVerdicts(data) {
    var out = slot('verdicts');
    if (!data.verdicts.length) return out.appendChild(empty('No critic verdicts yet.'));
    var latest = {};
    data.verdicts.forEach(function (v) {
      if (!latest[v.task] || v.attempt > latest[v.task]) latest[v.task] = v.attempt;
    });
    data.verdicts.forEach(function (v) {
      var card = el('div', { class: 'card' });
      var label = v.task + (v.attempt > 1 || v.attempt < latest[v.task] ? ', attempt ' + v.attempt + (v.attempt === latest[v.task] ? ' (current)' : ' (superseded)') : '');
      card.appendChild(el('div', { class: 'head crit' }, el('strong', { text: label }), pill(v.result.toLowerCase(), v.result)));
      card.appendChild(el('p', { class: 'muted', text: 'Critic: ' + (v.critic || 'unknown') + (v.commit ? ' · reviewed commit ' + v.commit.slice(0, 7) : '') }));
      card.appendChild(el('p', null, el('strong', { text: 'Biggest remaining gap: ' }), v.gap || 'not recorded'));
      var href = evidenceHref(data.repo, v.evidence);
      if (href) card.appendChild(el('p', null, link(href, 'Evidence')));
      out.appendChild(card);
    });
  }

  // ------------------------------------------------------------ tests
  function renderTests(data) {
    var out = slot('tests');
    out.appendChild(empty('Measured results only. Anything not measured yet says so.'));
    TEST_KINDS.forEach(function (kind) {
      var rows = data.tests.filter(function (t) {
        return t.kind === kind[0];
      });
      out.appendChild(el('h3', { text: kind[1] }));
      if (!rows.length) return out.appendChild(empty('Not measured yet.'));
      var list = el('ul', { class: 'plain' });
      rows.forEach(function (t, i) {
        var line = el('li', { class: 'card' }, el('strong', { text: t.result }), el('div', { class: 'muted' }, shortId(t.task || '') + ' · ' + t.label + ' ', t.file ? link(t.file, 'file') : null));
        if (i === 0) line.setAttribute('data-latest', 'true');
        list.appendChild(line);
      });
      out.appendChild(list);
    });
  }

  // ------------------------------------------------------------ blockers and gaps
  function renderGaps(data) {
    var out = slot('gaps');
    function block(title, items, none) {
      out.appendChild(el('h3', { text: title }));
      if (!items.length) return out.appendChild(empty(none));
      var list = el('ul', { class: 'plain' });
      items.forEach(function (b) {
        list.appendChild(el('li', { class: 'card' }, b.task ? el('strong', { text: shortId(b.task) + ': ' }) : null, b.text));
      });
      out.appendChild(list);
    }
    block('Blockers', data.blockers, 'No blockers.');
    block('Next gaps', data.nextGaps, 'No open gaps recorded.');
  }

  // ------------------------------------------------------------ start
  var status = document.getElementById('status');
  Promise.all([
    fetchJson('data.json'),
    fetchJson('build.json').catch(function () {
      return null;
    }),
  ])
    .then(function (results) {
      var data = results[0];
      var build = results[1];
      status.hidden = true;
      renderBuild(data, build);
      renderPhases(data);
      renderTasks(data);
      renderShots(data);
      renderVerdicts(data);
      renderTests(data);
      renderGaps(data);
      document.documentElement.setAttribute('data-ready', 'true');
    })
    .catch(function (err) {
      status.className = 'notice error';
      status.textContent = 'Could not load progress/data.json: ' + err.message;
    });
})();
