#!/usr/bin/env bash
# Full rebuild after the backfill: data, features, model selection on 2020-2022 (holdout stays closed).
# Stops before `model final`: the validation results are read first.
set -euo pipefail
cd "$(dirname "$0")/.."
P=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8
step() { echo "=== $(date +%T) $*"; "$P" -m vnq "$@"; }
step normalize
step db
step qa
step features --freq month,week
step model prep
step model fm
step model grid
step model grid_nm
step model report
step model survivorship
step model gbm
echo "=== $(date +%T) done (before final)"
