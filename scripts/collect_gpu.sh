#!/usr/bin/env bash
# Build a complete, isolated run. The supplied data and submission remain intact.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z ${PYTHON:-} && -x .work/cuda-env/bin/python ]]; then
    PYTHON="$PWD/.work/cuda-env/bin/python"
fi
py=$(command -v "${PYTHON:-python}")
[[ $py = /* ]] || py="$PWD/$py"
source scripts/env.sh
export PYTHON="$py" PYTHONUNBUFFERED=1
export BATCH="${BATCH:-512}"
"$py" - <<'PY'
import os
import torch
batch = int(os.environ["BATCH"])
if not 1 <= batch <= 512:
    raise SystemExit("BATCH must be between 1 and 512 requests.")
if not torch.cuda.is_available():
    raise SystemExit("CUDA unavailable. No results were changed.")
if not torch.cuda.is_bf16_supported(including_emulation=False):
    raise SystemExit("This experiment requires native BF16.")
if "RTX 5090" not in torch.cuda.get_device_name(0):
    raise SystemExit("Select the RTX 5090 with CUDA_VISIBLE_DEVICES for this run.")
print(torch.__version__, torch.cuda.get_device_name(0))
# Verify an actual BF16 GPU kernel, not just enumeration.
x = torch.ones(64, 64, device="cuda", dtype=torch.bfloat16)
if not (x @ x == 64).all().item():
    raise SystemExit("CUDA BF16 kernel check failed.")
free, total = torch.cuda.mem_get_info()
print(f"Free / total GiB: {free/2**30:.2f} / {total/2**30:.2f}")
PY
bash scripts/model.sh
run=$(mktemp -d "$PWD/.work/cuda-XXXXXX")
mkdir -p "$run/data/cpu_reference" "$run/.work" "$run/results" "$run/report"
cp -R moe scripts tests requirements.txt README.md "$run/"
cp report/*.py report/*.typ.in "$run/report/"
cp data/{prompts.jsonl,PROVENANCE.md,model.sha256,LICENSE-GSM8K.txt} "$run/data/"
ref=data/cpu_reference
if [[ ! -f "$ref/collector.json" ]]; then ref=data; fi
cp "$ref"/{collector.json,trace.npz} "$run/data/cpu_reference/"
ln -s "$PWD/.work/model" "$run/.work/model"
echo "New CUDA experiment in $run"
cd "$run"
source scripts/env.sh
"$py" -m moe.collect --device cuda --count 8 --batch 8 --steps 2 --out data/pilot
"$py" -m moe.collect --device cuda --count 512 --batch "$BATCH" --steps 64 --out data
"$py" scripts/verify_routes.py
"$py" scripts/verify_gpu.py --require-5090
"$py" scripts/compare_devices.py
for stage in fit evaluate controls robust; do
    "$py" -m "moe.$stage"
done
"$py" -m moe.device_replay
"$py" scripts/audit.py
bash scripts/reproduce.sh .work/reproduction 2>&1 | tee results/reproduction.log
"$py" -m report.build
"$py" -m report.readme
"$py" scripts/package.py
echo "Verified experiment and report saved in $run"
