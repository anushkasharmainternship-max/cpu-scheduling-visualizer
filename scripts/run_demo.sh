#!/usr/bin/env bash
# One-command demonstration: checks Python, installs requirements,
# runs all tests, runs every module on both datasets and collects evidence.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null || { echo "Python 3 not found"; exit 1; }
echo ">> Using $($PY --version)"

echo ">> Installing requirements"
$PY -m pip install -q -r requirements.txt 2>/dev/null \
  || $PY -m pip install -q --break-system-packages -r requirements.txt

echo ">> Running tests"
$PY -m pytest -q tests | tee output/test_results.txt

for ds in data/textbook.json data/server_load.json; do
  echo ">> Full analysis on $ds"
  $PY main.py --demo "$ds"
done

echo ">> Invalid input check (expected to fail cleanly)"
$PY main.py --demo data/invalid_workload.json || echo "   (rejected as expected)"

echo ">> Live system snapshot"
bash scripts/sysinfo.sh output/system_snapshot.txt > /dev/null

echo ">> Evidence collected:"
ls -1 output output/traces output/charts
echo ">> Last log entries:"
tail -n 8 logs/activity.log
