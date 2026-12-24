/* YooLab Tools — CTA click separation tracker (local counts + GoatCounter event).
 *
 * What this does, with no cookies and no PII:
 *   1. On a click on any <a data-cta-placement="..."> link, dispatches a
 *      `yoolab_cta_click` CustomEvent on `document` (detail carries cta_tool,
 *      cta_placement, cta_campaign, link_url, page_path, is_qa and ts).
 *   2. If a `window.dataLayer` array already exists (for example once a
 *      GTM/GA4 snippet is added later), pushes a GA4-style `yoolab_cta_click`
 *      event object to it (including is_qa).
 *   3. Increments a per-slot counter in localStorage: normal visits under
 *      `yoolab_cta_counts_v1`, QA visits under `yoolab_cta_qa_counts_v1`
 *      (per-browser only). Wrapped in try/catch so private mode or disabled
 *      storage cannot break navigation.
 *   4. Sends one GoatCounter event per CTA click:
 *        cta_<tool>_<placement>
 *      (tool = data-cta-tool, placement = data-cta-placement, each lowercased
 *      and reduced to [a-z0-9_-]) through
 *      window.goatcounter.count({ event: true, path, title, referrer: '' }).
 *      The call is non-blocking: preventDefault() is never called and href /
 *      rel / target are never touched, so an external Gumroad link opens as
 *      usual. Clicks that happen before count.js has defined
 *      goatcounter.count are queued and flushed once it is ready.
 *
 * GoatCounter guards (no event is sent in these cases):
 *   - QA visit: ?qa=1, ?qa=true or ?utm_source=qa (same rule as
 *     tool-engage.js). On QA pages goatcounter.count is also neutralised once
 *     count.js defines it, so no pageview or event can reach /count.
 *   - GoatCounter skip flag: localStorage.getItem('skipgc') === 't'
 *     (set by GoatCounter's own "skip tracking" opt-out).
 *
 * QA separation: a page opened with `?qa=1` (or `?qa=true`) or `?utm_source=qa`
 * marks its CTA clicks `is_qa: true` and counts them in the separate
 * `yoolab_cta_qa_counts_v1` key, so QA/test clicks never pollute the normal
 * `yoolab_cta_counts_v1` totals. Normal visitors (no such query parameter) are
 * recorded exactly as before with `is_qa: false`. Link hrefs, UTM parameters
 * and the CTA URLs themselves are never modified.
 *
 * The listener runs in the capture phase and never calls preventDefault() and
 * never touches rel/target, so navigation and rel="noopener" behave exactly as
 * written in the HTML.
 */
(function () {
  'use strict';

  var COUNTS_KEY = 'yoolab_cta_counts_v1';
  var QA_COUNTS_KEY = 'yoolab_cta_qa_counts_v1';
  var GC_EVENT_PREFIX = 'cta_';
  var GC_QUEUE_MAX = 25;
  var GC_FLUSH_POLL_MS = 250;
  var GC_FLUSH_POLL_MAX = 120;

  function isQaVisit() {
    try {
      var q = window.location.search || '';
      if (typeof window.URLSearchParams === 'function') {
        var params = new window.URLSearchParams(q);
        var qa = (params.get('qa') || '').toLowerCase();
        var source = (params.get('utm_source') || '').toLowerCase();
        return qa === '1' || qa === 'true' || source === 'qa';
      }
      return /[?&](?:qa=(?:1|true)|utm_source=qa)(?:&|$)/i.test(q);
    } catch (e) {
      return false;
    }
  }

  function isSkipGc() {
    try {
      return window.localStorage.getItem('skipgc') === 't';
    } catch (e) {
      return false;
    }
  }

  function skipGoatCounter() {
    return isQaVisit() || isSkipGc();
  }

  function slug(value, fallback) {
    var s = String(value == null ? '' : value).toLowerCase();
    s = s.replace(/[^a-z0-9_-]+/g, '-').replace(/-{2,}/g, '-').replace(/^[-_]+|[-_]+$/g, '');
    return s || fallback;
  }

  function goatCounterEventPath(tool, placement) {
    return GC_EVENT_PREFIX + slug(tool, 'unknown') + '_' + slug(placement, 'unknown');
  }

  function countClick(storageKey, tool, placement) {
    try {
      var raw = window.localStorage.getItem(storageKey);
      var counts = raw ? JSON.parse(raw) : {};
      if (!counts || typeof counts !== 'object' || Array.isArray(counts)) counts = {};
      var key = tool + ':' + placement;
      counts[key] = (typeof counts[key] === 'number' ? counts[key] : 0) + 1;
      window.localStorage.setItem(storageKey, JSON.stringify(counts));
    } catch (e) { /* storage unavailable: ignore */ }
  }

  // ---- GoatCounter event delivery (queued until count.js is ready) ----
  var gcQueue = [];
  var gcPollTimer = null;

  function deliverGc(item) {
    try {
      var gc = window.goatcounter;
      if (gc && typeof gc.count === 'function') {
        gc.count(item);
        return true;
      }
    } catch (e) {}
    return false;
  }

  function flushGcQueue() {
    if (skipGoatCounter()) { gcQueue.length = 0; return; }
    while (gcQueue.length) {
      if (!deliverGc(gcQueue[0])) return;
      gcQueue.shift();
    }
  }

  function scheduleGcFlush() {
    if (gcPollTimer) return;
    if (typeof window.setInterval !== 'function') return;
    var tries = 0;
    gcPollTimer = window.setInterval(function () {
      tries += 1;
      flushGcQueue();
      if (!gcQueue.length || tries >= GC_FLUSH_POLL_MAX) {
        window.clearInterval(gcPollTimer);
        gcPollTimer = null;
      }
    }, GC_FLUSH_POLL_MS);
  }

  function trackGoatCounter(tool, placement, link) {
    if (skipGoatCounter()) return;
    var path = goatCounterEventPath(tool, placement);
    var title = '';
    try {
      title = (link && link.textContent ? link.textContent : '').replace(/\s+/g, ' ').trim().slice(0, 80);
    } catch (e) { title = ''; }
    var item = { event: true, path: path, title: title || path, referrer: '' };
    if (!deliverGc(item)) {
      if (gcQueue.length >= GC_QUEUE_MAX) gcQueue.shift();
      gcQueue.push(item);
      scheduleGcFlush();
    }
  }

  window.addEventListener('load', flushGcQueue);
  if (document.readyState === 'complete') { window.setTimeout(flushGcQueue, 0); }

  // Extra safety on QA: once count.js defines goatcounter.count, neutralise it
  // so neither the pageview nor any event can reach the GoatCounter /count
  // endpoint (same guard flag as tool-engage.js, so the two scripts cooperate).
  if (isQaVisit()) {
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

  function handleClick(event) {
    var target = event.target;
    if (!target || typeof target.closest !== 'function') return;
    var link = target.closest('a[data-cta-placement]');
    if (!link) return;

    var tool = link.getAttribute('data-cta-tool') || 'unknown';
    var placement = link.getAttribute('data-cta-placement') || 'unknown';
    var campaign = link.getAttribute('data-cta-campaign') || '';
    var linkUrl = link.href || '';
    var pagePath = window.location.pathname;
    var isQa = isQaVisit();
    var detail = {
      event: 'yoolab_cta_click',
      cta_tool: tool,
      cta_placement: placement,
      cta_campaign: campaign,
      link_url: linkUrl,
      page_path: pagePath,
      is_qa: isQa,
      ts: new Date().toISOString()
    };

    try {
      document.dispatchEvent(new CustomEvent('yoolab_cta_click', { detail: detail }));
    } catch (e) {}

    try {
      if (Array.isArray(window.dataLayer)) {
        window.dataLayer.push({
          event: 'yoolab_cta_click',
          cta_tool: tool,
          cta_placement: placement,
          cta_campaign: campaign,
          link_url: linkUrl,
          page_path: pagePath,
          is_qa: isQa
        });
      }
    } catch (e) {}

    countClick(isQa ? QA_COUNTS_KEY : COUNTS_KEY, tool, placement);

    trackGoatCounter(tool, placement, link);
  }

  document.addEventListener('click', handleClick, true);
})();
