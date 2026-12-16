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
