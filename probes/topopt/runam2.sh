#!/bin/sh
# remaining overhang-filtered runs (runam.sh was stopped at its time limit during Aam-25)
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=.:probes/topopt
cd "$(dirname "$0")/../.."
uv run --with scikit-image python -u probes/topopt/opt.py --am A 0.25
uv run --with scikit-image python -u probes/topopt/opt.py --am B 0.6 0.4 0.25
