#!/bin/sh
# Regenerate tests/golden/<fixture>/*.csv by running the code tagged
# published-pnas-2017 under Python 2.7 in Docker.
set -eu
root=$(git rev-parse --show-toplevel)
pub=$(mktemp -d)
git -C "$root" archive published-pnas-2017 data_manager.py | tar -x -C "$pub"
docker build -q --platform linux/amd64 -t tdsm-legacy "$root/tests/golden/legacy"
docker run --rm --platform linux/amd64 \
    -v "$pub":/published:ro \
    -v "$root/tests/fixtures":/fixtures:ro \
    -v "$root/tests/golden":/golden \
    tdsm-legacy python /golden/legacy/dump_legacy.py
rm -rf "$pub"
