#!/bin/bash
# usage: runall.sh SIZE POSITION variant...   (one solve at a time)
size=$1; pos=$2; shift 2
for v in "$@"; do
  free -g | awk 'NR==2{print "free GB avail:", $7}'
  uv run python probes/resilience/rank.py run "$v" "$size" "$pos"
done
