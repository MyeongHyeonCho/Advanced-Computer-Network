#!/usr/bin/env bash
# Run separately on a CUDA-enabled host with the CUDA build of PyTorch.
set -euo pipefail
cd "$(dirname "$0")/.."
py=$(command -v "${PYTHON:-python}")
source scripts/env.sh
"$py" - <<'PY'
import torch
if not torch.cuda.is_available():
    raise SystemExit("CUDA unavailable. No results were changed.")
print(torch.__version__, torch.cuda.get_device_name(0))
PY
bash scripts/model.sh
run=$(mktemp -d "$PWD/.work/cuda-XXXXXX")
mkdir -p "$run/data" "$run/.work"
cp -R moe scripts "$run/"
cp data/prompts.jsonl "$run/data/"
ln -s "$PWD/.work/model" "$run/.work/model"
echo "New CUDA experiment in $run"
cd "$run"
"$py" -m moe.collect --device cuda --count 8 --batch 8 --steps 2 --out data/pilot
"$py" -m moe.collect --device cuda --count 512 --batch "${BATCH:-8}" --steps 64 --out data
for stage in fit evaluate controls robust; do
    "$py" -m "moe.$stage"
done
"$py" scripts/audit.py
echo "New results saved in $run/results"
