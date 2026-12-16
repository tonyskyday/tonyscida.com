#!/bin/sh
# Builds the site (normal and hide_performances) and runs every check.
set -e
cd "$(dirname "$0")/.."
HIDE_DIR="${TMPDIR:-/tmp}/tonyscida-hide-perf-site"
bundle exec jekyll build -q
python3 _tests/check_home.py _site/index.html
bundle exec jekyll build -q -d "$HIDE_DIR" --config _config.yml,_tests/hide_perf.yml
python3 _tests/check_home.py "$HIDE_DIR/index.html" --hide-perf
node --test _tests/
