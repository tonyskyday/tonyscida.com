/* Homepage behavior: hide past performances, "See all dates", and ?subject= form preselect. */
(function (global) {
  'use strict';

  function pad(n) {
    return (n < 10 ? '0' : '') + n;
  }

  // YYYY-MM-DD in the visitor's local time.
  function localISODate(now) {
    return now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
  }

  // Indexes of dates on or after today (ISO strings compare correctly as text).
  function upcomingIndexes(dates, today) {
    var out = [];
    for (var i = 0; i < dates.length; i++) {
      if (dates[i] >= today) out.push(i);
    }
    return out;
  }

  // Phone shows one date, desktop shows three, before "See all dates".
  function seeAllNeeded(count) {
    return { phone: count > 1, desktop: count > 3 };
  }

  // Index of the ?subject= value among the select's option values, or -1.
  function matchSubject(search, values) {
    var m = /[?&]subject=([^&#]*)/.exec(search || '');
    if (!m || !m[1]) return -1;
    try {
      return values.indexOf(decodeURIComponent(m[1].replace(/\+/g, ' ')));
    } catch (e) {
      return -1; // malformed escape such as "100%"
    }
  }

  function initPerformances(doc, today) {
    var card = doc.querySelector('.card--perf');
    if (!card) return;
    var list = card.querySelector('.perf-list');
    var items = card.querySelectorAll('.perf-item');
    var dates = [];
    for (var i = 0; i < items.length; i++) dates.push(items[i].getAttribute('data-date') || '');
    var keep = upcomingIndexes(dates, today);
    for (var j = 0; j < items.length; j++) {
      if (keep.indexOf(j) === -1) items[j].parentNode.removeChild(items[j]);
    }
    var count = keep.length;
    card.classList.toggle('is-empty', count === 0);
    card.classList.toggle('is-full', count >= 3);
    var more = card.querySelector('.perf-more');
    var need = seeAllNeeded(count);
    if (!list || !more || !need.phone) return;
    list.setAttribute('data-collapsed', '');
    card.classList.toggle('has-more-phone', need.phone);
    card.classList.toggle('has-more-desktop', need.desktop);
    more.hidden = false;
    more.addEventListener('click', function () {
      list.removeAttribute('data-collapsed');
      card.classList.remove('has-more-phone', 'has-more-desktop');
      more.hidden = true;
    });
  }

  function initSubject(doc, search) {
    var sel = doc.getElementById('interest');
    if (!sel) return;
    var values = [];
    for (var i = 0; i < sel.options.length; i++) values.push(sel.options[i].value);
    var idx = matchSubject(search, values);
    if (idx === -1) return;
    sel.selectedIndex = idx;
    var contact = doc.getElementById('contact');
    var name = doc.getElementById('name');
    // The browser's own jump to #contact runs after this script and resets focus,
    // so scroll and focus once the page has finished loading.
    var land = function () {
      setTimeout(function () {
        if (contact) contact.scrollIntoView();
        if (name) name.focus({ preventScroll: true });
      }, 0);
    };
    if (doc.readyState === 'complete') land();
    else global.addEventListener('load', land);
  }

  // Cards linking to "?subject=…#contact" set the dropdown in place instead of reloading the page.
  function initSubjectLinks(doc) {
    var sel = doc.getElementById('interest');
    var contact = doc.getElementById('contact');
    if (!sel || !contact) return;
    var values = [];
    for (var i = 0; i < sel.options.length; i++) values.push(sel.options[i].value);
    var links = doc.querySelectorAll('a[href*="subject="][href$="#contact"]');
    for (var j = 0; j < links.length; j++) {
      links[j].addEventListener('click', function (e) {
        var idx = matchSubject(this.search, values);
        if (idx === -1 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
        e.preventDefault();
        sel.selectedIndex = idx;
        contact.scrollIntoView({ behavior: smoothScroll() ? 'smooth' : 'auto' });
        var name = doc.getElementById('name');
        if (name) name.focus({ preventScroll: true });
      });
    }
  }

  function smoothScroll() {
    return !(global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  var api = { localISODate: localISODate, upcomingIndexes: upcomingIndexes, seeAllNeeded: seeAllNeeded, matchSubject: matchSubject };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else if (global.document) {
    var start = function () {
      initPerformances(global.document, localISODate(new Date()));
      initSubject(global.document, global.location.search);
      initSubjectLinks(global.document);
    };
    if (global.document.readyState === 'loading') {
      global.document.addEventListener('DOMContentLoaded', start);
    } else {
      start();
    }
  }
})(this);
