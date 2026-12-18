#!/usr/bin/env bash
# Builds the C/C++ extensions the experiments load with ctypes. The original project did not record
# these commands; they are the plain flags that produced working libraries with gcc 15.2 (see docs/reproducing.md).
set -eu
cd "$(dirname "$0")/../experiments"
gcc -O2 -shared -fPIC -o interval-precomp/_precomp.so interval-precomp/_precomp.c
g++ -O2 -std=c++17 -shared -fPIC -o extfield-ecdl/_extfield.so extfield-ecdl/_extfield.cpp
gcc -O2 -shared -fPIC -o herd-design/walk/_herd_walk.so herd-design/walk/_herd_walk.c
echo "built: interval-precomp/_precomp.so extfield-ecdl/_extfield.so herd-design/walk/_herd_walk.so"
