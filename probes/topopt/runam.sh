#!/bin/sh
# overhang-filtered runs, queued behind runall.sh (one heavy solve at a time)
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=.:probes/topopt
cd "$(dirname "$0")/../.."
while [ "$(grep -c 'done in' build/probes/topopt/runall.log)" -lt 8 ]; do sleep 10; done
uv run --with scikit-image python -u probes/topopt/opt.py --am A 0.6 0.4 0.25
uv run --with scikit-image python -u probes/topopt/opt.py --am B 0.6 0.4 0.25
