const test = require('node:test');
const assert = require('node:assert/strict');
const { localISODate, upcomingIndexes, seeAllNeeded, matchSubject } = require('../js/home.js');

const OPTIONS = ['', 'lessons', 'event', 'scale-shuffle', 'other'];

test('keeps_today', () => {
  assert.deepEqual(upcomingIndexes(['2026-12-15', '2026-12-16', '2026-12-22'], '2026-12-16'), [1, 2]);
});

test('drops_all_past', () => {
  assert.deepEqual(upcomingIndexes(['2026-12-06', '2026-12-07'], '2026-12-16'), []);
});

test('empty_input', () => {
  assert.deepEqual(upcomingIndexes([], '2026-12-16'), []);
});

test('localISODate_pads', () => {
  assert.equal(localISODate(new Date(2026, 0, 5, 23, 30)), '2026-01-05');
});

test('see_all_counts', () => {
  assert.deepEqual(seeAllNeeded(1), { phone: false, desktop: false });
  assert.deepEqual(seeAllNeeded(2), { phone: true, desktop: false });
  assert.deepEqual(seeAllNeeded(4), { phone: true, desktop: true });
});

test('matchSubject_known', () => {
  assert.equal(matchSubject('?subject=scale-shuffle', OPTIONS), 3);
  assert.equal(matchSubject('?subject=lessons', OPTIONS), 1);
});

test('matchSubject_unknown', () => {
  assert.equal(matchSubject('?subject=nope', OPTIONS), -1);
});

test('matchSubject_missing', () => {
  assert.equal(matchSubject('', OPTIONS), -1);
  assert.equal(matchSubject('?subject=', OPTIONS), -1);
});

test('matchSubject_malformed', () => {
  assert.equal(matchSubject('?subject=100%', OPTIONS), -1);
  assert.equal(matchSubject('?subject=%E0', OPTIONS), -1);
});

test('see_all_boundary_three', () => {
  assert.deepEqual(seeAllNeeded(3), { phone: true, desktop: false });
});

// Runs js/home.js the way a browser does (no module.exports), against a tiny fake DOM.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const SRC = fs.readFileSync(path.join(__dirname, '../js/home.js'), 'utf8');

function fakePage(search, activeId) {
  const log = [];
  const el = (id, extra) => ({ id, focus() { log.push('focus:' + id); doc.activeElement = this; }, scrollIntoView() { log.push('scroll:' + id); }, addEventListener() {}, ...extra });
  const body = el('body');
  const byId = {
    interest: el('interest', { options: OPTIONS.map((value) => ({ value })), selectedIndex: 0 }),
    contact: el('contact'),
    name: el('name'),
    message: el('message'),
  };
  const doc = {
    readyState: 'complete',
    body,
    activeElement: activeId ? byId[activeId] : body,
    getElementById: (id) => byId[id] || null,
    querySelector: () => null,
    querySelectorAll: () => [],
    addEventListener() {},
  };
  const win = { document: doc, location: { search }, addEventListener() {}, setTimeout: (fn) => fn(), matchMedia: () => ({ matches: false }) };
  win.window = win;
  vm.runInNewContext(SRC, win);
  return { log, select: byId.interest };
}

test('startup_preselects_scale_shuffle', () => {
  const { log, select } = fakePage('?subject=scale-shuffle', null);
  assert.equal(select.selectedIndex, 3);
  assert.deepEqual(log, ['scroll:contact', 'focus:name']);
});

test('startup_respects_user_focus', () => {
  const { log, select } = fakePage('?subject=scale-shuffle', 'message');
  assert.equal(select.selectedIndex, 3);
  assert.deepEqual(log, [], 'must not move a visitor who is already in a field');
});

// A perf card with five upcoming dates, laid out like desktop: three shown until expanded.
function fakePerfCard() {
  const log = [];
  let collapsed = false;
  let onMore = null;
  const list = {
    setAttribute(name) { if (name === 'data-collapsed') collapsed = true; },
    removeAttribute(name) { if (name === 'data-collapsed') collapsed = false; },
  };
  const items = ['2099-01-01', '2099-02-01', '2099-03-01', '2099-04-01', '2099-05-01'].map((date, i) => ({
    i,
    attrs: { 'data-date': date },
    parentNode: list,
    getAttribute(name) { return this.attrs[name] ?? null; },
    setAttribute(name, value) { this.attrs[name] = value; },
    get offsetParent() { return collapsed && i >= 3 ? null : list; },
    focus() { log.push('focus:item' + i); },
  }));
  const more = { hidden: true, addEventListener(type, fn) { if (type === 'click') onMore = fn; } };
  const card = {
    classList: { toggle() {}, remove() {} },
    querySelector: (sel) => ({ '.perf-list': list, '.perf-more': more })[sel] || null,
    querySelectorAll: (sel) => (sel === '.perf-item' ? items : []),
  };
  const doc = {
    readyState: 'complete',
    body: {},
    activeElement: null,
    getElementById: () => null,
    querySelector: (sel) => (sel === '.card--perf' ? card : null),
    querySelectorAll: () => [],
    addEventListener() {},
  };
  doc.activeElement = doc.body;
  const win = { document: doc, location: { search: '' }, addEventListener() {}, setTimeout: (fn) => fn(), matchMedia: () => ({ matches: false }) };
  win.window = win;
  vm.runInNewContext(SRC, win);
  return { log, items, more, click: () => onMore() };
}

test('see_all_moves_focus_to_first_revealed_date', () => {
  const { log, items, more, click } = fakePerfCard();
  assert.equal(more.hidden, false);
  click();
  assert.equal(more.hidden, true);
  assert.deepEqual(log, ['focus:item3'], 'focus must land on the first date the button revealed');
  assert.equal(items[3].attrs.tabindex, '-1');
});
