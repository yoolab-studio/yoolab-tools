/* YooLab Studio — QA "Test mode" banner.
 *
 * Shows one consistent, visible banner at the top of the page when the page is
 * opened in QA mode: ?qa=1, ?qa=true or ?utm_source=qa — the same rule the
 * shared /tool-engage.js and /cta-track.js QA guards already use.
 *
 * Display only: it does not touch GoatCounter, Kit or CTA tracking, adds no
 * requests, and does nothing on normal visits. The non-counting guards stay in
 * the existing inline window.goatcounter code and the shared scripts.
 */
(function () {
  'use strict';

  var QA_RE = /[?&](?:qa=(?:1|true)|utm_source=qa)(?:&|$)/i;
  if (!QA_RE.test(window.location.search || '')) return;

  function show() {
    if (!document.body || document.getElementById('qa-test-banner')) return;
    var bar = document.createElement('div');
    bar.id = 'qa-test-banner';
    bar.setAttribute('role', 'status');
    bar.setAttribute('data-qa-banner', '1');
    bar.style.cssText = [
      'display:block',
      'width:100%',
      'margin:0',
      'padding:.55rem 1rem',
      'background:#8E3F1F',
      'border-bottom:1px solid #6E2F16',
      'color:#FFFDF9',
      'font:600 .8125rem/1.45 "Inter",system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif',
      'letter-spacing:.01em',
      'text-align:center'
    ].join(';');
    bar.textContent = 'Test mode — QA view (?qa=1). Analytics and form submissions are disabled.';
    document.body.insertBefore(bar, document.body.firstChild);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', show);
  } else {
    show();
  }
})();
