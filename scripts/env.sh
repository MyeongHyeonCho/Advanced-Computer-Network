# Source this from the repository root.
mkdir -p .work/tmp
export TMPDIR="$PWD/.work/tmp" HF_HOME="$PWD/.work/hf" MPLCONFIGDIR="$PWD/.work/mpl"
export PIP_CACHE_DIR="$PWD/.work/pipcache" UV_CACHE_DIR="$PWD/.work/uvcache"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PATH="$PWD/.venv/bin:$PATH"
