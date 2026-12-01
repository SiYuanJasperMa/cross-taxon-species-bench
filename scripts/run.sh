#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.run --config "${SCI_CONFIG:-configs/models.json}" --cohort "${SCI_COHORT:-official-labels-v1}"
