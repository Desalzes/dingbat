#!/bin/bash
cd <engine-checkout>/herd-design
D="designs/n1_a.json designs/n1_c.json"
python3 bench_walk.py tune --designs $D --bits 36 --trials 1000 --kc 128 256 512 --dp 1 2 3 --jc 512 1024 2048 --procs 6 --out results/tune_walk_36_2026-11-18.json > results/tune_walk_36_2026-11-18.log 2>&1
python3 bench_walk.py eval --designs $D --bits 36 --trials 4000 --base-cell 256,2,1024 --tune results/tune_walk_36_2026-11-18.json --procs 6 --out results/stageC_walk_36_2026-11-18.json > results/stageC_walk_36_2026-11-18.log 2>&1
python3 bench_walk.py tune --designs $D --bits 40 --trials 1000 --kc 256 512 1024 --dp 2 3 4 --jc 2048 4096 8192 --procs 6 --out results/tune_walk_40_2026-11-18.json > results/tune_walk_40_2026-11-18.log 2>&1
python3 bench_walk.py eval --designs $D --bits 40 --trials 2000 --base-cell 512,3,8192 --tune results/tune_walk_40_2026-11-18.json --procs 6 --out results/stageC_walk_40_2026-11-18.json > results/stageC_walk_40_2026-11-18.log 2>&1
echo done > results/stageC.done
