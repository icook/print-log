# source this: puts the unpacked CalculiX (apt debs under ~/.local/share/fab/sysroot) on the path
S=$HOME/.local/share/fab/sysroot
L=$S/usr/lib/x86_64-linux-gnu
export LD_LIBRARY_PATH=$S/stub:$L:$L/blas:$L/lapack:$L/openblas-pthread
export CCX=$S/usr/bin/ccx
