# Refined BSD Leading-Coefficient and High-Rank Elliptic Curve Audits

Reproducible PARI/GP and pure-Python scripts accompanying `docs/refined-bsd-rank-ge-2-audit.md`.

## Layout

- `bsd/`: Core PARI/GP verification suite covering classical BSD leading terms (`verify_bsd_phase1.gp`), rank-2 Heegner collapse and Kolyvagin ring-class/derivative tests (`exp_a_heegner_collapse.gp`, `exp_a2_kolyvagin_ringclass.gp`, `exp_a3_kolyvagin_derivative.gp`), explicit 2-descent (`exp_b_2descent.gp`), p-adic BSD (`exp_c_padic_bsd.gp`), rank-3 `5077.a1` + 2-isogeny + Banwait CM regulator excess (`exp_c2_refined_bsd_leading.gp`), and Track A rank-4 `234446.a1` + `E_34` + Mordell scans (`exp_c3_track_a_rank4_and_sha.gp`, `exp_c3_track_a_part2.gp`).
- `bsd-suite/`: Extended PARI/GP sweeps for congruent-number twists, odd-twist scans, rank-2/3/4/5 `|Sha|` hunts, and `k3_fibration_conductor_probe.py`.
- `high-ranks/`: Standalone pure-Python verifiers (`verify_rank23_pure_python.py`, `verify_rank24_pure_python.py`) for Francesco Naccarato's `FNacc/High-ranks` infinite families (`rank >= 23` over `Q`, `rank >= 24` over `Q(i)`). Upstream multi-megabyte data files are not vendored here; clone `https://github.com/FNacc/High-ranks` locally and point the verifiers at its `rank23.py` / `rank24.py` files.

## Requirements

- PARI/GP (`gp >= 2.15`) for `.gp` scripts (up to 4 GB `parisizemax` for rank-3 p-adic modular symbols).
- Python 3 (`python3`, stdlib only) for `high-ranks/` and `k3_fibration_conductor_probe.py`.

## Quick Verification

```bash
gp -q bsd/verify_bsd_phase1.gp
gp -q bsd/exp_c2_refined_bsd_leading.gp
gp -q bsd/exp_c3_track_a_part2.gp
python3 bsd-suite/k3_fibration_conductor_probe.py
```

All outputs record numerical verification only and are kept strictly separate from formal Lean proofs in `formal/calc-theory/`.
