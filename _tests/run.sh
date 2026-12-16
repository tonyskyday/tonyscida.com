#!/bin/sh
# Builds the site three ways and runs the automated checks:
#   1. as deployed (_config.yml)
#   2. with hide_performances: true (_tests/hide_perf.yml)
#   3. with a fixed "today" and fixture performances (_tests/pinned.yml)
# then the unit tests for js/home.js. Browser-only behavior (layout, sticky panel,
# focus after a tap) is checked by hand; see _docs/plans/.
set -e
cd "$(dirname "$0")/.."
TMP="${TMPDIR:-/tmp}"
HIDE_DIR="$TMP/tonyscida-hide-perf-site"
PINNED_DIR="$TMP/tonyscida-pinned-site"

bundle exec jekyll build
python3 _tests/check_home.py _site/index.html

bundle exec jekyll build -d "$HIDE_DIR" --config _config.yml,_tests/hide_perf.yml
python3 _tests/check_home.py "$HIDE_DIR/index.html" --hide-perf

bundle exec jekyll build -d "$PINNED_DIR" --config _config.yml,_tests/pinned.yml
python3 _tests/check_home.py "$PINNED_DIR/index.html" --fixture --today 2026-04-01 --data-dir _tests/fixture_data

TZ=America/New_York node --test _tests/home.test.js
