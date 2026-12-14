#!/usr/bin/env bash
# Offline reproduction from the supplied routing trace. Run at project root.
set -euo pipefail
source scripts/env.sh
dest=${1:-.work/reproduction}
mkdir -p "$dest"
python -m pytest -q
python -m moe.fit --out "$dest"
python -m moe.evaluate --out "$dest"
python -m moe.controls --out "$dest"
python -m moe.robust --out "$dest"
python scripts/compare.py results "$dest"
