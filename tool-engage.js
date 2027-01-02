/* YooLab Tools — shared Kit deadline-reminder form and GoatCounter event wiring.
 *
 * Loaded with defer on the nine tool pages. All client-side; no cookies, no PII.
 *
 *   1. Kit form (form 10373460, uid cd9286e942): copies ?utm_campaign and ?src
 *      from the page URL into the hidden fields[utm_campaign] / fields[src]
 *      inputs (trimmed, max 100 characters) — the same rule as the home
 *      #newsletter form.
 *   2. QA guard: on ?qa=1 (?qa=true / ?utm_source=qa) the Kit section is marked
 *      data-qa="1", its submit is prevented and its button disabled, so no real
 *      Kit subscription can be created. GoatCounter events are never sent from a
 *      QA page either (the inline window.goatcounter.path guard on each page
 *      already drops the pageview, and this script adds no_events for count.js).
 *   3. GoatCounter events via window.goatcounter.count({event: true, path, title}).
 *      Each path is "<tool>-<action>" (tool = data-tool on .kit-reminder):
 *        <tool>-calculate   first user edit that recalculates (once per page
 *                           view; keystrokes in the same visit are not inflated),
 *                           a preset rate button, or [data-yl-event="calculate"]
 *        <tool>-example     click on [data-yl-event="example"]
 *        <tool>-copy        click on [data-yl-event="copy"]
 *        <tool>-print       click on [data-yl-event="print"]
 *        <tool>-copy_summary click on [data-yl-event="copy_summary"]
 *        <tool>-kit-submit  Kit form submit
 *        <tool>-tracker     click on the result Gumroad CTA [data-yl-event="tracker"]
 *      Events are queued until count.js has defined goatcounter.count and are
 *      delivered with the page's own GoatCounter endpoint.
 */
(function () {
  'use strict';

  var search = window.location.search || '';
  var QA_RE = /[?&](?:qa=(?:1|true)|utm_source=qa)(?:&|$)/i;
  var isQa = QA_RE.test(search);

  var sections = document.querySelectorAll('section.kit-reminder[data-tool]');
  var section = sections.length ? sections[0] : null;
  var tool = section ? (section.getAttribute('data-tool') || '') : '';
  if (!tool) {
    var parts = (window.location.pathname || '').replace(/^\/+|\/+$/g, '').split('/');
    tool = parts[parts.length - 1] || 'tool';
  }

  var params = null;
  try { params = new URLSearchParams(search); } catch (e) { params = null; }

  function titleFor(el, action) {
    if (el) {
      var t = el.getAttribute('data-yl-event-title');
      if (t) return t;
      var txt = (el.textContent || '').replace(/\s+/g, ' ').trim();
      if (txt) return txt;
      var aria = el.getAttribute('aria-label') || el.getAttribute('title');
      if (aria) return aria;
    }
    if (action === 'calculate') return 'Calculate';
    if (action === 'example') return 'Use example';
    if (action === 'copy') return 'Copy result';
    if (action === 'print') return 'Print';
    if (action === 'copy_summary') return 'Copy summary';
    if (action === 'kit-submit') return 'Kit form submit';
    return 'Gumroad CTA click';
  }

  // ---- GoatCounter event delivery (queued until count.js is ready) ----
  var queue = [];

  function deliver(item) {
    try {
      var gc = window.goatcounter;
      if (gc && typeof gc.count === 'function') {
        gc.count(item);
        return true;
      }
    } catch (e) {}
    return false;
  }

  function flush() {
    if (isQa) { queue.length = 0; return; }
    while (queue.length) {
      if (!deliver(queue[0])) return;
      queue.shift();
    }
  }

  function isSkipGc() {
    try {
      return window.localStorage.getItem('skipgc') === 't';
    } catch (e) {
      return false;
    }
  }

  function track(path, title) {
    if (isQa || isSkipGc() || !path) return;
    var item = { event: true, path: path, title: title || '', referrer: '' };
    if (!deliver(item)) queue.push(item);
  }

  window.addEventListener('load', flush);
  if (document.readyState === 'complete') { setTimeout(flush, 0); }

  // Extra safety on QA: once count.js defines goatcounter.count, neutralise it so
  // neither the pageview nor any event can reach the GoatCounter /count endpoint.
  if (isQa) {
    var neuter = function () {
      try {
        var gc = window.goatcounter;
        if (gc && typeof gc.count === 'function' && !gc.__ylQaGuard) {
          gc.count = function () {};
          gc.__ylQaGuard = true;
        }
      } catch (e) {}
    };
    document.addEventListener('DOMContentLoaded', neuter);
    window.addEventListener('load', neuter);
    if (document.readyState !== 'loading') neuter();
  }

  // ---- Kit reminder forms: UTM hidden fields, QA guard, submit event ----
  Array.prototype.forEach.call(sections, function (sec) {
    var form = sec.querySelector('form.kit-form');
    if (!form) return;

    ['utm_campaign', 'src'].forEach(function (key) {
      var input = form.querySelector('input[name="fields[' + key + ']"]');
      if (!input) return;
      var value = '';
      try { value = params ? (params.get(key) || '') : ''; } catch (e) { value = ''; }
      value = value.trim().slice(0, 100);
      if (value) input.value = value;
    });

    if (isQa) {
      sec.setAttribute('data-qa', '1');
      form.addEventListener('submit', function (e) { e.preventDefault(); });
      var btn = form.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
    } else {
      form.addEventListener('submit', function () {
        var secTool = sec.getAttribute('data-tool') || tool;
        var submitBtn = form.querySelector('button[type="submit"]');
        track(secTool + '-kit-submit', titleFor(submitBtn, 'kit-submit'));
      });
    }
  });

  // ---- Calculate: first user-driven recalculation, presets, explicit buttons ----
  var calcFired = false;

  function fireCalculate() {
    if (calcFired) return;
    calcFired = true;
    track(tool + '-calculate', 'Calculate');
  }

  function onEdit(e) {
    var t = e.target;
    if (!t || typeof t.closest !== 'function') return;
    if (t.closest('.kit-reminder')) return;
    var tag = (t.tagName || '').toLowerCase();
    if (tag !== 'input' && tag !== 'select' && tag !== 'textarea') return;
    fireCalculate();
  }
  document.addEventListener('input', onEdit, true);
  document.addEventListener('change', onEdit, true);

  // ---- Click events: example, copy, tracker, calculate button, preset rate ----
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t || typeof t.closest !== 'function') return;

    var preset = t.closest('.preset-btn');
    if (preset) { fireCalculate(); return; }

    var el = t.closest('[data-yl-event]');
    if (!el) return;
    var action = el.getAttribute('data-yl-event');
    if (action === 'calculate') { fireCalculate(); return; }
    if (action === 'example' || action === 'copy' || action === 'tracker' ||
        action === 'print' || action === 'copy_summary') {
      var path = el.getAttribute('data-yl-event-path') || (tool + '-' + action);
      track(path, titleFor(el, action));
      return;
    }
    if (action === 'kit-submit') {
      track(tool + '-kit-submit', titleFor(el, 'kit-submit'));
    }
  }, true);
})();
