// Kraken monitoring dashboard -- vanilla JS, no build step. Polls status.json (written by
// bin/generateStatus.py, shipped to the web root by the existing rsync bridge) and re-renders
// in place, so the page feels live even though the underlying mechanism is periodic
// regeneration + rsync, not a persistent backend.
(function () {
  'use strict';

  var POLL_MS = 20000;

  function esc(s) {
    var d = document.createElement('div');
    d.textContent = String(s);
    return d.innerHTML;
  }

  // plots are refetched when status.json was regenerated, not on every poll: a fresh URL each
  // poll reloaded every image, the page collapsed while they loaded and the scroll jumped back up
  var STAMP = 0;
  function bustImg(url) {
    return url + (url.indexOf('?') === -1 ? '?' : '&') + 't=' + STAMP;
  }

  // replace the content only when it changed, and hold its height until the new images have
  // loaded, so a redraw does not move the page under the reader
  function setContent(out, html) {
    if (out.getAttribute('data-html') === html) return;
    out.style.minHeight = out.offsetHeight + 'px';
    out.innerHTML = html;
    out.setAttribute('data-html', html);
    var imgs = out.querySelectorAll('img'), left = imgs.length;
    function done() { if (--left <= 0) out.style.minHeight = ''; }
    if (!left) { out.style.minHeight = ''; return; }
    for (var i = 0; i < imgs.length; i++) {
      if (imgs[i].complete) done();
      else { imgs[i].addEventListener('load', done); imgs[i].addEventListener('error', done); }
    }
  }

  function badge(health) {
    var h = health || 'unknown';
    return '<span class="badge badge-' + esc(h) + '">' + esc(h) + '</span>';
  }

  // second badge, only when the cataloging is behind (output waiting, nothing catalogued lately)
  function catalogBadge(v) {
    if (!v.catalog_health || v.catalog_health === 'ok') return '';
    var label = v.catalog_health === 'stalled' ? 'catalog stalled' : 'catalog slow';
    return ' <span class="badge badge-' + esc(v.catalog_health) + '" title="' +
           esc(v.n_nocatalog + ' file(s) waiting, last catalog entry ' + fmtAge(v.catalog_lag_s)) +
           '">' + esc(label) + '</span>';
  }

  function fmtAge(age_s) {
    if (age_s === null || age_s === undefined || age_s < 0) return 'unknown';
    if (age_s < 120) return age_s + 's ago';
    if (age_s < 7200) return Math.round(age_s / 60) + 'm ago';
    return Math.round(age_s / 3600) + 'h ago';
  }

  function link(path, text) {
    return '<a href="detail.html?path=' + encodeURIComponent(path) + '">' + esc(text) + '</a>';
  }

  // Route a .out/.err link through the in-page viewer (renderLogView) instead of straight to the
  // raw file: a raw text/plain response is rendered by the browser's own built-in viewer, whose
  // font comes from the browser's "monospace" preference -- not from this site's CSS. Fetching
  // and displaying it ourselves in .logview (which uses the embedded Kraken Mono @font-face)
  // makes the font the same everywhere, independent of the viewer's own settings.
  function viewLink(filePath) {
    return 'detail.html?file=' + encodeURIComponent(filePath);
  }

  // no-op today: the single call site a future read/write "actions" layer would hook into
  // (e.g. resubmit/resync buttons keyed off node.id) without touching the render functions above.
  function renderActions(node) {
    return '';
  }

  function heartbeatText(tree) {
    return badge(tree.heartbeat.health) + ' heartbeat ' + esc(fmtAge(tree.heartbeat.age_s)) +
           ' -- generated ' + esc(fmtAge(Math.round(Date.now() / 1000) - tree.generated_at));
  }

  // One line at the top of every page (overview, campaign, sample, agent): health, the counts and other
  // facts as short items, and the heartbeat at the right end. The plots follow right below.
  function statusLine(tree, health, items) {
    return '<div class="statusline">' + health +
      items.filter(function (i) { return i; }).map(function (i) {
        return '<span class="item">' + i + '</span>';
      }).join('') +
      '<span class="beat">' + heartbeatText(tree) + '</span></div>';
  }

  // count items: "<b>2,523</b>/2,525 done", then "missing 2", "run 0", ... (zeros greyed)
  function countItems(c) {
    if (c.n_total === undefined) return [];
    function one(label, n) {
      return '<span class="' + (n ? '' : 'zero') + '">' + esc(label) + ' <b>' + num(n) + '</b></span>';
    }
    return ['<b>' + num(c.n_done) + '</b>/' + num(c.n_total) + ' done',
            one('missing', c.n_total - c.n_done), one('run', c.n_running), one('idle', c.n_idle),
            one('held', c.n_held), one('nocat', c.n_nocatalog)];
  }

  function plotsDiv(base, plots) {
    if (!plots || !plots.length) return '';
    return '<div class="plots">' + plots.map(function (p) {
      var url = base + p;
      return '<a href="' + url + '"><img src="' + bustImg(url) + '"></a>';
    }).join('') + '</div>';
  }

  function num(n) {
    return (n === undefined || n === null) ? '' : Number(n).toLocaleString('en-US');
  }

  // one row per campaign version; the active and the inactive ones go into two sections of the
  // same table, so their columns line up
  function campaignRow(config, version, v) {
    return countRow(link(config + '/' + version, config + '/' + version), v);
  }

  // the same columns for a campaign on the overview and a sample on the campaign page
  function countHeader(what) {
    return '<thead><tr><th>Health</th><th>' + esc(what) + '</th><th class="num">Done</th>' +
      '<th class="num">Total</th><th class="num">Missing</th><th class="num">Run</th>' +
      '<th class="num">Idle</th><th class="num">Held</th><th class="num">NoCat</th></tr></thead>';
  }

  function countRow(nameHtml, v) {
    var has = v.n_total !== undefined;
    return '<tr><td class="health">' + badge(v.health) + catalogBadge(v) + '</td>' +
      '<td class="name">' + nameHtml + '</td>' +
      ['n_done', 'n_total'].map(function (k) { return '<td class="num">' + (has ? num(v[k]) : '') + '</td>'; }).join('') +
      '<td class="num">' + (has ? num(v.n_total - v.n_done) : '') + '</td>' +
      ['n_running', 'n_idle', 'n_held', 'n_nocatalog'].map(function (k) {
        return '<td class="num' + (has && v[k] ? '' : ' zero') + '">' + (has ? num(v[k]) : '') + '</td>';
      }).join('') + '</tr>';
  }

  function renderOverview(tree) {
    var out = document.getElementById('campaigns');
    if (!out) return;

    var active = [], inactive = [];
    Object.keys(tree.campaigns).sort().forEach(function (config) {
      Object.keys(tree.campaigns[config]).sort().forEach(function (version) {
        var v = tree.campaigns[config][version];
        (v.active ? active : inactive).push(campaignRow(config, version, v));
      });
    });
    if (!active.length && !inactive.length) {
      out.innerHTML = '<p>(no campaigns found)</p>';
      return;
    }

    function section(title, rows, cls) {
      return '<tbody class="' + cls + '"><tr class="section"><th colspan="9">' + esc(title) +
             ' <span class="count">' + rows.length + '</span></th></tr>' +
             (rows.length ? rows.join('') : '<tr><td colspan="9" class="none">none</td></tr>') + '</tbody>';
    }
    out.innerHTML = statusLine(tree, '', ['active <b>' + active.length + '</b>',
                                          'not active <b>' + inactive.length + '</b>']) +
      '<table class="campaigns">' + countHeader('Campaign') +
      section('Active', active, 'active') + section('Not active', inactive, 'inactive') + '</table>';
  }

  function renderVersion(tree, config, version) {
    var v = tree.campaigns[config] && tree.campaigns[config][version];
    if (!v) return '<p>Unknown campaign/version: ' + esc(config) + '/' + esc(version) + '</p>';

    var html = '<h1 class="pagetitle">' + esc(config) + '/' + esc(version) + '</h1>';
    var pys = Object.keys(v.pys).map(function (py) {
      return esc(py) + (v.pys[py] ? ' (active)' : '');
    }).join(', ');
    var cat = (v.catalog_lag_s !== null && v.catalog_lag_s !== undefined) ?
              'catalog ' + esc(fmtAge(v.catalog_lag_s)) : '';
    // raw files as short links: status, incomplete, queue (+ the py when there are several)
    var several = Object.keys(v.pys).length > 1;
    var raw = v.status_files.concat(v.incomplete_files, v.queue_file).map(function (f) {
      var label = f.replace(/\.html$/, '');
      label = several ? label.replace('-', ' ') : label.replace(/-.*$/, '');
      return '<a href="reviewd/' + config + '/' + version + '/' + f + '" title="' + esc(f) + '">' +
             esc(label) + '</a>';
    }).join(' ');
    html += statusLine(tree, badge(v.health) + catalogBadge(v),
                       countItems(v).concat([pys ? 'py ' + pys : '', cat, raw]));
    html += plotsDiv('reviewd/' + config + '/' + version + '/', v.plots);

    html += renderActions(v);

    var names = Object.keys(v.samples).sort();
    html += '<h2>Samples (' + names.length + ')</h2>' +
      '<table class="campaigns samplelist">' + countHeader('Dataset') + '<tbody>' +
      names.map(function (dataset) {
        return countRow(link(v.samples[dataset].id, dataset), v.samples[dataset]);
      }).join('') + '</tbody>';
    html += '</table>';

    return html;
  }

  function renderSample(tree, config, version, dataset) {
    var v = tree.campaigns[config] && tree.campaigns[config][version];
    var s = v && v.samples[dataset];
    if (!s) return '<p>Unknown sample: ' + esc(config) + '/' + esc(version) + '/' + esc(dataset) + '</p>';

    var base = 'reviewd/' + config + '/' + version + '/' + dataset + '/';
    var html = '<h1 class="pagetitle">' + link(config + '/' + version, config + '/' + version) +
               ' / <span class="dataset">' + esc(dataset) + '</span></h1>';
    var files = s.readme.concat(s.ncounts_err).map(function (f) {
      return '<a href="' + base + f + '">' + esc(f) + '</a>';
    }).join(' ');
    html += statusLine(tree, badge(s.health), countItems(s).concat([files]));
    html += plotsDiv(base, s.plots);

    html += renderActions(s);

    html += '<h2>Job logs</h2>';
    if (!s.job_logs || !s.job_logs.length) {
      html += '<p>No .out/.err pairs on disk for this sample right now.</p>';
    } else {
      html += '<p>Most recent on top.</p><table class="jobs"><tr>' +
        '<th>Index</th><th>Base</th><th>out [kB] / modified</th><th>err [kB] / modified</th></tr>';
      s.job_logs.forEach(function (p, i) {
        html += '<tr><td>' + (i + 1) + '</td>' +
          '<td>' + esc(p.base) + '</td>' +
          '<td><a href="' + viewLink(base + p.out) + '">' + Math.round(p.out_size / 1000) + '</a> ' +
            esc(new Date(p.out_mtime * 1000).toLocaleString()) + '</td>' +
          '<td><a href="' + viewLink(base + p.err) + '">' + Math.round(p.err_size / 1000) + '</a> ' +
            esc(new Date(p.err_mtime * 1000).toLocaleString()) + '</td></tr>';
      });
      html += '</table>';
    }

    return html;
  }

  var LOGVIEW_MAX_CHARS = 300000; // tail this many chars of a large .out/.err; the crash/traceback
                                   // that matters for debugging a held job is always at the end.
  var logViewFetched = null; // guards against re-fetching the same file on every 20s status poll

  function renderLogView(filePath) {
    var out = document.getElementById('content');
    if (!out) return;

    if (logViewFetched === filePath) return; // already loaded this file, leave it on screen
    logViewFetched = filePath;

    var title = filePath.split('/').pop();
    out.innerHTML = '<h1>' + esc(title) + '</h1>' +
      '<p><a href="' + esc(filePath) + '">raw file</a></p>' +
      '<div class="logview">Loading...</div>';

    fetch(filePath, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.text();
    }).then(function (text) {
      var view = out.querySelector('.logview');
      if (!view) return; // navigated away while the fetch was in flight
      var shown = text;
      var note = '';
      if (text.length > LOGVIEW_MAX_CHARS) {
        shown = text.slice(-LOGVIEW_MAX_CHARS);
        note = '<p>Showing the last ' + Math.round(LOGVIEW_MAX_CHARS / 1000) + 'kB of ' +
          Math.round(text.length / 1000) + 'kB -- see the raw file link above for the rest.</p>';
      }
      out.innerHTML = '<h1>' + esc(title) + '</h1>' +
        '<p><a href="' + esc(filePath) + '">raw file</a></p>' +
        note + '<div class="logview">' + esc(shown) + '</div>';
    }).catch(function (ex) {
      out.innerHTML = '<h1>' + esc(title) + '</h1>' +
        '<p>Could not load this file: ' + esc(ex.message) + '</p>';
    });
  }

  // what each agent does and how often (agents/*-Template, cycle seconds from setup.sh)
  var AGENTS = {
    catalogd: ['checkFile queue, catalogs and status pages', 'every 5 min'],
    cleanupd: ['held jobs: save logs, count failures, condor_rm', 'every 5 min'],
    monitord: ['cataloging activity plots', 'every 5 min'],
    reviewd:  ['find missing units and submit them', 'every hour']
  };

  // log file label: the current log, or the start time of an older one (<agent>-<epoch>.log)
  function logLabel(name, l) {
    var m = l.match(/-(\d{9,})\.log$/);
    if (!m) return l === name + '.log' ? 'current' : l;
    var d = new Date(Number(m[1]) * 1000);
    function two(n) { return (n < 10 ? '0' : '') + n; }
    return two(d.getMonth() + 1) + '/' + two(d.getDate()) + ' ' + two(d.getHours()) + ':' + two(d.getMinutes());
  }

  function renderAgent(tree, name) {
    var a = tree.agents[name];
    if (!a) return '<p>Unknown agent: ' + esc(name) + '</p>';
    var info = AGENTS[name] || ['', ''];

    var html = '<h1 class="pagetitle">' + esc(name) +
               (info[0] ? ' <span class="dataset">' + esc(info[0]) + '</span>' : '') + '</h1>';
    var logs = a.logs.map(function (l) {
      return '<a href="' + name + '/' + l + '" title="' + esc(l) + '">' + esc(logLabel(name, l)) + '</a>';
    }).join(' ');
    html += statusLine(tree, '', [esc(info[1]), logs ? 'logs ' + logs : '']);
    html += plotsDiv(name + '/', a.plots);

    return html;
  }

  function renderDetail(tree) {
    var out = document.getElementById('content');
    if (!out) return;

    var params = new URLSearchParams(window.location.search);
    var file = params.get('file');
    var agent = params.get('agent');
    var path = params.get('path');

    if (file) {
      renderLogView(file);
      return;
    }
    if (agent) {
      setContent(out, renderAgent(tree, agent));
      return;
    }
    if (!path) {
      out.innerHTML = '<p>No path given.</p>';
      return;
    }

    var f = path.split('/');
    if (f.length === 2) {
      setContent(out, renderVersion(tree, f[0], f[1]));
    } else if (f.length === 3) {
      setContent(out, renderSample(tree, f[0], f[1], f[2]));
    } else {
      out.innerHTML = '<p>Malformed path: ' + esc(path) + '</p>';
    }
  }

  // mark the button of the page shown: the agent on detail.html?agent=NAME, otherwise the
  // overview button (the overview itself and the campaign/sample pages reached from it)
  function markCurrentAgent() {
    var agent = new URLSearchParams(window.location.search).get('agent');
    var btns = document.querySelectorAll('.agentbar a.agent-btn');
    for (var i = 0; i < btns.length; i++) {
      var name = new URLSearchParams(btns[i].search).get('agent');
      if (agent ? name === agent : btns[i].classList.contains('home')) {
        btns[i].classList.add('current');
        btns[i].setAttribute('aria-current', 'page');
      }
    }
  }

  function refresh() {
    fetch('status.json', { cache: 'no-store' }).then(function (r) {
      return r.json();
    }).then(function (tree) {
      STAMP = tree.generated_at || 0;
      renderOverview(tree);
      renderDetail(tree);
    }).catch(function (ex) {
      console.error('status.json fetch failed', ex);
    });
  }

  // auto reload is off by default: polling every 20s redrew the page and refetched status.json
  // for nobody's benefit most of the time. A button in the agent bar turns it on; the choice
  // is remembered (localStorage) across pages and visits.
  var KEY = 'krakenAutoReload', timer = null;
  function autoReload() {
    try { return window.localStorage.getItem(KEY) === 'on'; } catch (e) { return false; }
  }
  function setAutoReload(on, btn) {
    try { window.localStorage.setItem(KEY, on ? 'on' : 'off'); } catch (e) {}
    if (timer) { clearInterval(timer); timer = null; }
    if (on) { refresh(); timer = setInterval(refresh, POLL_MS); }
    btn.classList.toggle('on', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.title = on ? 'auto reload every ' + POLL_MS / 1000 + ' s is on -- click to stop' :
                     'page shows the state when it was loaded -- click to reload every ' +
                     POLL_MS / 1000 + ' s';
  }
  function addReloadButton() {
    var bar = document.querySelector('.agentbar');
    if (!bar) return;
    var btn = document.createElement('a');
    btn.className = 'agent-btn reload';
    btn.href = '#';
    btn.setAttribute('role', 'button');
    btn.innerHTML = '<span>auto reload</span>';
    btn.addEventListener('click', function (ev) {
      ev.preventDefault();
      setAutoReload(!btn.classList.contains('on'), btn);
    });
    bar.insertBefore(btn, bar.querySelector('.copyright'));
    setAutoReload(autoReload(), btn);
  }

  markCurrentAgent();
  addReloadButton();
  if (!timer) refresh();
})();
