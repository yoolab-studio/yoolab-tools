/* YooLab Studio — mobile header menu.
 *
 * Below the 900px desktop breakpoint the header is one compact 56px row:
 * the wordmark on the left and a hamburger button on the right. The primary
 * nav and the Deadline reminders CTA (same link, same attributes) live in a
 * dropdown panel that this script toggles. Desktop layout is unchanged and
 * the button stays hidden there.
 *
 * Accessibility: aria-expanded / aria-label on the button, Escape closes the
 * menu and returns focus to the button, clicking outside or following a link
 * closes it, and resizing to the desktop layout closes it. No network calls.
 */
(function () {
  'use strict';

  var header = document.querySelector('.site-header');
  if (!header) return;
  var container = header.querySelector('.container');
  var nav = header.querySelector('.nav');
  if (!container || !nav) return;

  if (!nav.id) nav.id = 'site-nav';

  var BURGER = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 7h16M4 12h16M4 17h16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  var CLOSE = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'menu-btn';
  btn.setAttribute('aria-controls', nav.id);
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-label', 'Open menu');
  btn.innerHTML = BURGER;
  container.appendChild(btn);

  header.classList.add('menu-ready');

  function isOpen() { return header.classList.contains('menu-open'); }

  function setOpen(open) {
    header.classList.toggle('menu-open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    btn.innerHTML = open ? CLOSE : BURGER;
  }

  btn.addEventListener('click', function () { setOpen(!isOpen()); });

  document.addEventListener('keydown', function (e) {
    if ((e.key === 'Escape' || e.key === 'Esc') && isOpen()) {
      setOpen(false);
      btn.focus();
    }
  });

  document.addEventListener('click', function (e) {
    // composedPath() keeps the original element even when the button's icon
    // markup is swapped inside the click handler (which detaches e.target).
    var path = e.composedPath ? e.composedPath() : [];
    var inside = path.indexOf(header) !== -1 || header.contains(e.target);
    if (isOpen() && !inside) setOpen(false);
  });

  nav.addEventListener('click', function (e) {
    if (e.target && e.target.closest && e.target.closest('a')) setOpen(false);
  });

  window.addEventListener('resize', function () {
    if (window.innerWidth >= 900 && isOpen()) setOpen(false);
  });
})();
