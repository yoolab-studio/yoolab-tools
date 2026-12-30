/* YooLab Studio — shared right rail (Recent Updates, Recent Tools).
 *
 * 1. Recent Updates: reads /data/tax_updates.json (schema yoolab-tax-updates-v1)
 *    and re-renders [data-rail-updates]. The static list in the HTML mirrors the
 *    JSON for no-JS visitors; if the fetch fails the static list stays.
 * 2. Recent Tools: stores the last 3 tool pages opened in this browser under
 *    localStorage key "yoolab_recent_tools_v1" (safe try/catch fallback when
 *    storage is unavailable or the value is corrupt) and renders
 *    [data-rail-recent]. Only same-site /tools/{freelance|meals|makers|trades|party|learning}/<slug>/
 *    paths are accepted (3R 2026-12-30: makers + party tools added; 4R: trades + learning).
 *
 * No cookies, no PII, no third-party requests. The calendar (.ics) link is a
 * plain static download link in the rail markup.
 */
(function () {
  'use strict';

  var RECENT_KEY = 'yoolab_recent_tools_v1';
  var MAX_RECENT = 3;
  var UPDATES_URL = '/data/tax_updates.json';
  var TOOL_RE = /^\/tools\/(?:freelance|meals|makers|trades|party|learning)\/[a-z0-9-]+\/$/;
  var HREF_RE = /^\/tools\/(?:freelance|meals|makers|trades|party|learning)\/[a-z0-9-]+\/$/;

  function qs(sel, root) {
    try { return (root || document).querySelector(sel); } catch (e) { return null; }
  }

  // ---- Recent Updates (static list is the no-JS / fetch-failure fallback) ----
  var updatesList = qs('[data-rail-updates]');

  function renderUpdates(cfg) {
    if (!updatesList || !cfg || !Array.isArray(cfg.updates) || !cfg.updates.length) return;
    var frag = document.createDocumentFragment();
    cfg.updates.slice(0, 4).forEach(function (u) {
      if (!u || typeof u.title !== 'string' || !u.title) return;
      var li = document.createElement('li');
      if (typeof u.href === 'string' && HREF_RE.test(u.href)) {
        var a = document.createElement('a');
        a.href = u.href;
        a.textContent = u.title;
        li.appendChild(a);
      } else {
        var span = document.createElement('span');
        span.textContent = u.title;
        li.appendChild(span);
      }
      if (typeof u.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(u.date)) {
        var t = document.createElement('time');
        t.dateTime = u.date;
        t.textContent = u.date;
        li.appendChild(t);
      }
      frag.appendChild(li);
    });
    if (frag.childNodes.length) updatesList.replaceChildren(frag);
  }

  if (updatesList && typeof window.fetch === 'function') {
    window.fetch(UPDATES_URL, { cache: 'no-cache' })
      .then(function (r) { return r && r.ok ? r.json() : null; })
      .then(function (cfg) {
        if (cfg && cfg.schema === 'yoolab-tax-updates-v1') renderUpdates(cfg);
      })
      .catch(function () { /* keep the static fallback list */ });
  }

  // ---- Recent Tools (localStorage, last 3 tool pages) ----
  function readRecent() {
    try {
      var raw = window.localStorage.getItem(RECENT_KEY);
      var list = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(list)) return [];
      return list.filter(function (it) {
        return it && typeof it.href === 'string' && HREF_RE.test(it.href) &&
          typeof it.title === 'string' && it.title.trim().length > 0;
      }).map(function (it) {
        return { href: it.href, title: it.title.trim().slice(0, 90) };
      }).slice(0, MAX_RECENT);
    } catch (e) { return []; }
  }

  function writeRecent(list) {
    try { window.localStorage.setItem(RECENT_KEY, JSON.stringify(list)); } catch (e) { /* storage unavailable */ }
  }

  function pageTitle() {
    var h1 = qs('main h1') || qs('h1');
    var text = (h1 && h1.textContent ? h1.textContent : (document.title || '')).replace(/\s+/g, ' ').trim();
    if (!h1) text = text.replace(/\s*\|\s*YooLab.*$/i, '');
    return text.slice(0, 90);
  }

  function currentTool() {
    var path = window.location.pathname || '';
    if (!TOOL_RE.test(path)) return null;
    return { href: path, title: pageTitle() };
  }

  var recentList = qs('[data-rail-recent]');

  function renderRecent(list) {
    if (!recentList) return;
    var frag = document.createDocumentFragment();
    if (!list.length) {
      var li = document.createElement('li');
      li.className = 'site-rail__empty';
      li.textContent = 'Tools you open are listed here (saved in this browser only).';
      frag.appendChild(li);
    } else {
      list.forEach(function (it) {
        var item = document.createElement('li');
        var a = document.createElement('a');
        a.href = it.href;
        a.textContent = it.title;
        item.appendChild(a);
        frag.appendChild(item);
      });
    }
    recentList.replaceChildren(frag);
  }

  var recent = readRecent();
  var tool = currentTool();
  if (tool) {
    recent = recent.filter(function (it) { return it.href !== tool.href; });
    recent.unshift(tool);
    recent = recent.slice(0, MAX_RECENT);
    writeRecent(recent);
  }
  renderRecent(recent);
})();
