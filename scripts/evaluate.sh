#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cohort="${SCI_COHORT:-benchmark-v1.0}"
MPLCONFIGDIR=/tmp/species-vision-mpl .venv/bin/python -m src.score --cohort "$cohort" --models gpt61sol,deepseek,gpt56sol,glm54,seed21,bioclip
MPLCONFIGDIR=/tmp/species-vision-mpl .venv/bin/python -m src.report --cohort "$cohort"
.venv/bin/python -m src.site
