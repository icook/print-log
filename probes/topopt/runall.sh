#!/bin/sh
# sequential optimisation runs (one heavy solve at a time); 4 BLAS threads, the host is shared
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=.:probes/topopt
cd "$(dirname "$0")/../.."
uv run --with scikit-image python -u probes/topopt/opt.py A 0.6 0.4 0.25 0.15
uv run --with scikit-image python -u probes/topopt/opt.py B 0.6 0.4 0.25 0.15
