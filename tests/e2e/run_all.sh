#!/bin/bash
# The short way to tests/kit.py:   bash tests/e2e/run_all.sh OUT_FOLDER [suite ...]
cd "$(dirname "$0")/../.." || exit 1
OUT=${1:-/tmp/dvsynq_all}; shift
python3 tests/kit.py --out "$OUT" ${1:+--only "$@"}; echo DONE >> "$OUT/summary.txt"
