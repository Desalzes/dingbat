#!/bin/bash
# Stage D: distinguished-point table capped at 2^16 entries; both arms retuned under the cap.
cd <engine-checkout>/herd-design
CAP=65536
DES="$@"   # design files that passed Stage C
pick() { python3 -c "
import json,sys; rows=[r for r in json.load(open(sys.argv[1])) if r['design']=='sotav2']
b=min(rows,key=lambda r:r['score']); print('%d,%d,%d'%(b['kang_cnt'],b['dp_bits'],b['jmp_cnt']))" "$1"; }
python3 bench_walk.py tune --designs sotav2 $DES --bits 36 --trials 1000 --dp-cap $CAP --kc 128 256 512 --dp 2 3 4 5 --jc 512 1024 2048 --procs 6 --out results/tune_walk_cap_36_2026-11-18.json > results/tune_walk_cap_36_2026-11-18.log 2>&1
python3 bench_walk.py eval --designs $DES --bits 36 --trials 4000 --dp-cap $CAP --base-cell $(pick results/tune_walk_cap_36_2026-11-18.json) --tune results/tune_walk_cap_36_2026-11-18.json --procs 6 --out results/stageD_walk_36_2026-11-18.json > results/stageD_walk_36_2026-11-18.log 2>&1
python3 bench_walk.py tune --designs sotav2 $DES --bits 40 --trials 1000 --dp-cap $CAP --kc 256 512 1024 --dp 3 4 5 6 --jc 2048 4096 8192 --procs 6 --out results/tune_walk_cap_40_2026-11-18.json > results/tune_walk_cap_40_2026-11-18.log 2>&1
python3 bench_walk.py eval --designs $DES --bits 40 --trials 2000 --dp-cap $CAP --base-cell $(pick results/tune_walk_cap_40_2026-11-18.json) --tune results/tune_walk_cap_40_2026-11-18.json --procs 6 --out results/stageD_walk_40_2026-11-18.json > results/stageD_walk_40_2026-11-18.log 2>&1
echo done > results/stageD.done
