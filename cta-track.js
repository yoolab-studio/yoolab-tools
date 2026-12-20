/* YooLab Tools — CTA click separation tracker (local, client-side only).
 *
 * What this does, with no third-party service, no cookies and no network calls:
 *   1. On a click on any <a data-cta-placement="..."> link, dispatches a
 *      `yoolab_cta_click` CustomEvent on `document` (detail carries cta_tool,
 *      cta_placement, cta_campaign, link_url, page_path and ts).
 *   2. If a `window.dataLayer` array already exists (for example once a
 *      GTM/GA4 snippet is added later), pushes a GA4-style `yoolab_cta_click`
 *      event object to it.
 *   3. Increments a per-slot counter in localStorage under `yoolab_cta_counts_v1`
 *      (per-browser only, never sent anywhere). Wrapped in try/catch so private
 *      mode or disabled storage cannot break navigation.
 *
 * What this does NOT do: no network requests, no cookies, no PII, no server-side
 * or Gumroad-side tracking. Google Search Console does not receive these clicks.
 * Once GA4/GTM is configured with a measurement/container ID, the dataLayer
 * event above can be forwarded to GA4; until then every separation is local.
 *
 * The listener runs in the capture phase and never calls preventDefault() and
 * never touches rel/target, so navigation and rel="noopener" behave exactly as
 * written in the HTML.
 */
(function () {
  'use strict';

  var COUNTS_KEY = 'yoolab_cta_counts_v1';

  function countClick(tool, placement) {
    try {
      var raw = window.localStorage.getItem(COUNTS_KEY);
      var counts = raw ? JSON.parse(raw) : {};
      if (!counts || typeof counts !== 'object' || Array.isArray(counts)) counts = {};
      var key = tool + ':' + placement;
      counts[key] = (typeof counts[key] === 'number' ? counts[key] : 0) + 1;
      window.localStorage.setItem(COUNTS_KEY, JSON.stringify(counts));
    } catch (e) { /* storage unavailable: ignore */ }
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
    var detail = {
      event: 'yoolab_cta_click',
      cta_tool: tool,
      cta_placement: placement,
      cta_campaign: campaign,
      link_url: linkUrl,
      page_path: pagePath,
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
          page_path: pagePath
        });
      }
    } catch (e) {}

    countClick(tool, placement);
  }

  document.addEventListener('click', handleClick, true);
})();
