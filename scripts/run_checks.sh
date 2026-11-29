#!/usr/bin/env bash
# Reproducible checks: unit + audio tests, then the real-Chrome microphone test. Needs: python deps from requirements-dev.txt,
# models in ./models (python scripts/get_models.py with MODEL_DIR=./models), node + puppeteer-core in tests/browser, google-chrome.
set -e
cd "$(dirname "$0")/.."
export MODEL_DIR="${MODEL_DIR:-$PWD/models}" BOLKHATA_DB="$(mktemp -d)/check.db" PORT=3000
python -m pytest -q tests
python app/server.py >/tmp/bolkhata-server.log 2>&1 & SRV=$!
trap 'kill $SRV' EXIT
sleep 3
(cd tests/browser && node e2e.js)
