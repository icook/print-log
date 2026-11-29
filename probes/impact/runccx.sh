#!/bin/bash
# usage: runccx.sh <dir containing job.inp> [threads]
source "$(dirname "$0")/ccx-env.sh"
export OMP_NUM_THREADS=${2:-6} CCX_NPROC_EQUATION_SOLVER=${2:-6} CCX_NPROC_STIFFNESS_ASSEMBLY=${2:-6}
cd "$1" && rm -f job.frd job.dat job.sta job.cvg job.12d && time "$CCX" -i job > run.log 2>&1
