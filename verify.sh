#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover -s tests
python3 benchmark.py | diff - docs/results.md
python3 infra/pack.py
python3 app/server.py &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$pid"
python3 infra/smoke.py http://127.0.0.1:8080
node tests/ui.cjs
