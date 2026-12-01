#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cohort="${SCI_COHORT:-official-labels-v1}"
MPLCONFIGDIR=/tmp/species-vision-mpl .venv/bin/python -m src.score --cohort "$cohort" --models gpt61sol,deepseek,bioclip
MPLCONFIGDIR=/tmp/species-vision-mpl .venv/bin/python -m src.report --cohort "$cohort"
.venv/bin/python -m src.site
