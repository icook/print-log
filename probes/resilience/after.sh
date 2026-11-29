#!/bin/bash
# usage: after.sh WAITFILE SIZE POSITION variant...  waits for WAITFILE to exist, then runall.sh
w=$1; shift
until [ -f "$w" ]; do sleep 20; done
exec "$(dirname "$0")/runall.sh" "$@"
