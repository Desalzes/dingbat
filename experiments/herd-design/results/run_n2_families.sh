#!/bin/bash
cd <engine-checkout>/herd-design
python3 optimize.py densities --family "6;0:1;1:0;1:3;2:3" --restarts 4 --iters 30000 --polish 100 --seed 21 --out designs/n2_m6_4h.json > results/n2_m6_4h.log 2>&1 &
python3 optimize.py densities --family "4;0:0;1:0;1:2;2:2" --restarts 4 --iters 30000 --polish 100 --seed 22 --out designs/n2_m4_4h.json > results/n2_m4_4h.log 2>&1 &
python3 optimize.py densities --family "4;0:0;1:0;1:-;2:2" --restarts 4 --iters 30000 --polish 100 --seed 23 --out designs/n2_m4_4h_free.json > results/n2_m4_4h_free.log 2>&1 &
python3 optimize.py densities --family "8;0:2;1:0;2:0;2:4" --restarts 4 --iters 30000 --polish 100 --seed 24 --out designs/n2_m8_4h.json > results/n2_m8_4h.log 2>&1 &
wait
echo done > results/n2_families.done
