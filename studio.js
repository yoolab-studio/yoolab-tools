/* YooLab Studio: search, next tax date, theme and print. No cookies, no
 * network calls except this site's own /data/catalog.json, and nothing the
 * visitor types is stored or sent. Every feature has a plain-HTML fallback. */
(function () {
  'use strict';
  var d = document;
  var root = d.documentElement;
  var ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.500"/><path d="M15.500 15.500 21 21"/></svg>';
  var qa = /[?&](?:qa=(?:1|true)|utm_source=qa)(?:&|$)/i.test(location.search);
  function keepQa(href) { return qa && href.charAt(0) === '/' ? href.replace(/(\?[^#]*)?(#.*)?$/, function (_m, q, h) { return (q ? q + '&' : '?') + 'qa=1' + (h || ''); }) : href; }

  // ---- catalogue ------------------------------------------------------------
  var job = null;
  function catalog() {
    if (!job) job = fetch('/data/catalog.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(function (e) { job = null; throw e; });
    return job;
  }
  function norm(s) { return String(s || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9$%/]+/g, ' ').trim(); }
  function find(cat, q) {
    var words = norm(q).split(' ').filter(Boolean);
    if (!words.length) return [];
    return cat.items.map(function (it, n) {
      var title = ' ' + norm(it.title), rest = ' ' + norm(it.words + ' ' + (it.group || '') + ' ' + it.tab), line = ' ' + norm(it.line), score = 0;
      for (var i = 0; i < words.length; i++) {
        var w = ' ' + words[i];
        if (title.indexOf(w) > -1) score += 6; else if (rest.indexOf(w) > -1) score += 3; else if (line.indexOf(w) > -1) score += 2; else return null;
      }
      return { it: it, s: score - n / 1000 };
    }).filter(Boolean).sort(function (a, b) { return b.s - a.s; }).slice(0, 7).map(function (x) { return x.it; });
  }
  function draw(list, box, q) {
    box.textContent = '';
    if (!norm(q)) return 0;
    if (!list.length) {
      var li = d.createElement('li'), p = d.createElement('p'), a = d.createElement('a');
      p.textContent = 'Nothing matches that yet. ';
      a.href = keepQa('/tools/'); a.textContent = 'See every tool'; a.style.display = 'inline'; a.style.padding = '0'; a.style.textDecoration = 'underline';
      p.appendChild(a); li.appendChild(p); box.appendChild(li); return 0;
    }
    list.forEach(function (it) {
      var li = d.createElement('li'), a = d.createElement('a'), img = new Image(72, 45), t = d.createElement('span'), b = d.createElement('b'), s = d.createElement('small');
      a.href = keepQa(it.href); if (/^http/.test(it.href)) { a.target = '_blank'; a.rel = 'noopener'; }
      img.src = it.art; img.alt = ''; b.textContent = it.title; s.textContent = it.line;
      a.setAttribute('data-cta-tool', 'search'); a.setAttribute('data-cta-placement', it.id);
      t.appendChild(b); t.appendChild(s); a.appendChild(img); a.appendChild(t); li.appendChild(a); box.appendChild(li);
    });
    return list.length;
  }
  function wire(input, box, status, after) {
    var turn = 0;
    function run() {
      var mine = ++turn, q = input.value;
      catalog().then(function (cat) {
        if (mine !== turn) return;
        var n = draw(find(cat, q), box, q);
        status.textContent = norm(q) ? (n ? n + (n === 1 ? ' match' : ' matches') : 'No matches') : '';
        if (after) after(!!norm(q));
      }).catch(function () { status.textContent = 'Search could not load. Open the Tools page instead.'; });
    }
    input.addEventListener('input', run);
    function keys(e) {
      var links = Array.prototype.slice.call(box.querySelectorAll('a')), at = links.indexOf(d.activeElement);
      if (e.key === 'ArrowDown' && links.length) { e.preventDefault(); links[Math.min(at + 1, links.length - 1)].focus(); }
      if (e.key === 'ArrowUp' && at > -1) { e.preventDefault(); if (at === 0) input.focus(); else links[at - 1].focus(); }
      if (e.key === 'Enter' && d.activeElement === input) { e.preventDefault(); if (links[0]) links[0].click(); }
    }
    input.addEventListener('keydown', keys); box.addEventListener('keydown', keys);
    return run;
  }

  // ---- header search: a dialog --------------------------------------------------
  var opener = d.querySelector('[data-yl-find]');
  if (opener && window.HTMLDialogElement) {
    var dlg = null;
    opener.setAttribute('role', 'button'); opener.setAttribute('aria-haspopup', 'dialog');
    var open = function () {
      if (!dlg) {
        dlg = d.createElement('dialog'); dlg.className = 'yl-dialog'; dlg.setAttribute('aria-label', 'Search the studio');
        dlg.innerHTML = '<form method="dialog"><label class="yl-search">' + ICON + '<input type="search" autocomplete="off" spellcheck="false" aria-label="Search the studio" placeholder="Late fee, 1099, unit price"></label><button class="yl-close">Close</button></form><ul class="yl-hits"></ul><p role="status" style="position:absolute;clip-path:inset(50%)"></p>';
        d.body.appendChild(dlg);
        wire(dlg.querySelector('input'), dlg.querySelector('.yl-hits'), dlg.querySelector('[role=status]'));
        dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
      }
      dlg.showModal(); dlg.querySelector('input').focus();
    };
    opener.addEventListener('click', function (e) { e.preventDefault(); open(); });
    d.addEventListener('keydown', function (e) {
      var t = e.target;
      if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey && !/^(?:INPUT|TEXTAREA|SELECT)$/.test(t.tagName) && !t.isContentEditable && !d.querySelector('dialog[open]')) { e.preventDefault(); open(); }
    });
  }

  // ---- inline search on the home page ----------------------------------------------
  Array.prototype.forEach.call(d.querySelectorAll('[data-yl-search]'), function (box) {
    var input = box.querySelector('input'), pop = d.createElement('div'), ul = d.createElement('ul'), st = d.createElement('p');
    pop.className = 'yl-pop'; pop.hidden = true; ul.className = 'yl-hits'; st.setAttribute('role', 'status'); st.style.cssText = 'position:absolute;clip-path:inset(50%)';
    pop.appendChild(ul); box.appendChild(pop); box.appendChild(st);
    var run = wire(input, ul, st, function (on) { pop.hidden = !on; });
    box.addEventListener('submit', function (e) { e.preventDefault(); });
    d.addEventListener('click', function (e) { if (!box.contains(e.target)) pop.hidden = true; });
    box.addEventListener('keydown', function (e) { if (e.key === 'Escape') { pop.hidden = true; input.focus(); } });
    input.addEventListener('focus', function () { if (norm(input.value)) run(); });
    Array.prototype.forEach.call(d.querySelectorAll('[data-yl-try]'), function (b) { b.addEventListener('click', function () { input.value = b.textContent; input.focus(); run(); }); });
  });

  // ---- next tax date: right on the day the visitor looks ------------------------------
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function today() { var n = new Date(); return n.getFullYear() + '-' + ('0' + (n.getMonth() + 1)).slice(-2) + '-' + ('0' + n.getDate()).slice(-2); }
  var date = d.querySelector('[data-yl-date]');
  if (date) {
    var time = date.querySelector('time');
    if (time && time.dateTime < today()) {
      catalog().then(function (cat) {
        var hit = cat.dates.filter(function (x) { return x.date >= today(); })[0];
        if (!hit) { date.hidden = true; return; }
        var p = hit.date.split('-'), a = date.querySelector('a:not([download])');
        time.dateTime = hit.date; time.textContent = MONTHS[p[1] - 1] + ' ' + Number(p[2]);
        date.querySelector('p').textContent = hit.label; if (a) { a.textContent = hit.cta; a.href = hit.href; }
      }).catch(function () { date.hidden = true; });
    }
  }
  // Anything marked data-yl-until="2027-01-15" hides itself after that day.
  Array.prototype.forEach.call(d.querySelectorAll('[data-yl-until]'), function (el) { if (el.getAttribute('data-yl-until') < today()) el.hidden = true; });

  // ---- theme, print, email topic ---------------------------------------------------------
  var theme = d.querySelector('[data-yl-theme]');
  if (theme) {
    var label = function () { theme.textContent = root.getAttribute('data-theme') === 'dark' ? 'Light theme' : 'Dark theme'; };
    theme.hidden = false; label();
    theme.addEventListener('click', function () {
      var dark = root.getAttribute('data-theme') !== 'dark';
      if (dark) root.setAttribute('data-theme', 'dark'); else root.removeAttribute('data-theme');
      try { if (dark) localStorage.setItem('yoolab_theme_v1', 'dark'); else localStorage.removeItem('yoolab_theme_v1'); } catch (e) { /* storage off: the choice lasts for this page */ }
      label();
    });
  }
  d.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('[data-yl-print]')) window.print(); });
})();
