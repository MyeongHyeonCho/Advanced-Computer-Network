#!/usr/bin/env bash
# Offline reproduction from the supplied routing trace. Run at project root.
set -euo pipefail
source scripts/env.sh
py=${PYTHON:-python}
dest=${1:-.work/reproduction}
mkdir -p "$dest"
"$py" -m pytest -q
"$py" -m moe.fit --out "$dest"
"$py" -m moe.evaluate --out "$dest"
"$py" -m moe.controls --out "$dest"
"$py" -m moe.robust --out "$dest"
"$py" scripts/compare.py results "$dest"
if [[ -f results/device_replay.csv ]]; then
    "$py" -m moe.device_replay --out "$dest" --check
fi
