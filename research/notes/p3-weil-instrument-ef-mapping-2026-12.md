# P3 Recovery and Certificate Conversion Map: `weil_instrument` vs. Dec 13 RH Survey

- Date: 2026-12-13
- Priority lane: P3 (Certified Weil-form and explicit-formula numerical research, EF-002 through EF-010)
- Sources inspected: `riemann-study/notes/weil-instrument.md`, `riemann-study/checks/weil_instrument/*`, `riemann-study/checks/rank_trace_lemma32.py`, `research_notes/chatgpt-intake/rh-survey-2026-12.md`, `research_notes/chatgpt-intake/reposcert-inventory-2026-12.md`, and live `export.arxiv.org` metadata for `arXiv:2611.34546v3`.

## 1. Executed Fast Unit Test (2026-12-13)

- Command: `python3 riemann-study/checks/weil_instrument/test_window_basics.py` (wall time `< 1s`)
- Observed output: `test_window_basics: OK  (transform vs quadrature 6.4e-15, Poisson identity 8.5e-14, a(L,eta=0.2)=0.879332)`
- What it checks (floating-point numerical check):
  1. Closed-form complex Fourier transform `phihat(z, L, eta)` against 400,001-point trapezoid quadrature across 10 real/complex points including removable singularities (`err = 6.4e-15 < 2e-9`).
  2. Taper constant `a = (1 - eta) + eta * (1/3 + 5/(8*pi^2))` against appendix values `0.87933`, `0.93967`, `0.96983` (`< 1e-5`).
  3. Poisson identity `sum_k phihat(z - tau_k)^2 = L^2 a` at real and complex `z` (`8.5e-14 < 1e-8`).
  4. Delta-independent identity `v^T v = L^2 a` for off-line points (`< 1e-7`).

## 2. Inventory of Saved Nov 25 `weil_instrument` Outputs (STATIC INSPECTION OF SAVED LOGS, NOT RE-RUN ON 2026-12-13)

| Artifact | Saved Runtime | Exact Saved Numbers and Controls |
| --- | ---: | --- |
| `zeta_zeros.py` + `zeros_8500.log` (`zeros.npy`) | 50.4 s | 8,402 zeros up to `8499.848538084949` via Euler-Maclaurin `zeta(1/2+it)` (`M = 14`, step `0.01` + bisection). First-10 error `3.28e-10`; `N(1000) = 649`; `max |Z|` at roots `4.06e-11`; min gap `0.0377`. |
| `check1_planted.py` + `check1_output.txt` | 11 s | 178 planted worlds (18 structured at `T = 1000`, 80 lattice + 80 random at `T = 300`). Checks 7 matrix bounds (`P` PSD, `n+(Q) <= p`, `NEW`, `NEW1`, `simple_cert`, `distinct_cert`, `OLD`). 0 violations; 34 positive certificates (min slack `n_on - NEW = 7.39`, max `NEW/n_on = 0.829`); deliberate broken-bound control fails as required. Exact appendix match at `T = 1000` (`true zeros`: `NEW/N = +0.612`, `ratio = 1.387`; `all doubled`: `-1.548`, `2.774`). |
| `check2_real_zeros.py` + `check2_output.txt` | 224 s | Real zeros across `T in {400, 1000, 2000, 4000}` and `(lambda, eta) in {(1.0, 0.1), (0.9, 0.1), (1.0, 0.05)}`. Matches appendix `T = 1000` table to every printed digit (`NEW/N = 0.612 / 0.515 / 0.634`); at `T = 4000, lambda = 1.0, eta = 0.05`: `d = 4110`, `N(I) = 4356`, `trG = 4356.51`, `||G||^2 = 5931.86`, `ratio = 1.362`, `NEW/N = 0.638`, `OLD/N = 0.437`, `dist/N = 0.804`. |
| `check3_prime_side.py` + `check3_output.txt` | 29 s | Direct explicit-formula check `G_prime = G_zero` (`nu_X = mu + Pi_X + P_X`, `X = e^L`, trapezoid on `[T-250, 2T+250]` step `0.04` vs all 8,402 zeros + mirrors) across 4 windows. Max entrywise relative diff `1.42e-12` to `1.49e-10`; max eigenvalue diff `5.96e-12` to `5.72e-10`. Negative control (`drop_primes=True`, `T = 300, lambda = 1.0`): `max|dG|/max|G| = 4.90e-01`. |
| `checks/rank_trace_lemma32.py` | - | 200,000-trial random PSD + bounded-positive-index stress test of Lemma 3.2: `rank(P) >= 2 tr P + 4 tr Q - 4b - ||P+Q||^2`. |

## 3. Comparison Against Dec 13 Verified RH Survey Benchmarks

| Axis | Calc Theory `weil_instrument` (Nov 25) | Xu (`arXiv:2611.34546v3`, Nov 25 / Dec 8) | `josusanmartin/riemann` (Dec 13 `CT-RH-038`) |
| --- | --- | --- | --- |
| Regime | Finite-height reproduction of Anthropic Aug 2026 unconditional critical-line / simple / distinct Weil matrix (`T = 4000`: `0.638` simple, `0.804` distinct) | RH-conditional asymptotic simple & distinct zero proportions via local multiplicity test + mollified derivative + long mixed / fourth moments | RH-conditional asymptotic distinct-zero proportion via multi-taper / one-mark Feng detector SDP certificate (`P = 20`, 181 coords, 6 tapers, 9 detectors, 3-class lift, 16 PSD blocks) |
| Headline bounds | `NEW/N = 0.638`, `dist/N = 0.804` at `T = 4000` | `71.274066%` simple, `85.368230%` distinct; proves `0.7073646063` ceiling for second-order certificates of its type | `0.857560454520031` distinct (`71.512091%` simple via `N_s >= 2 N_d - N`) |
| Verification level | Floating-point IEEE-754 numerical check (uncertified zeros and trapezoid quadrature) | Exact rational arithmetic for constants (literature claim; not yet independently replayed) | Dual-kernel verified (`lean`, `nanoda`, `verifiedAt: 2026-12-13`, pinned commit `da03287216a6a4f9ce1ca2c3e1819f27cd3b0751`) |
| Distinct asset | Finite-height explicit-formula equality (`check3`, `1e-12` match) + 178 adversarial/off-line planted worlds (`check1`) | Exact rational second-order ceiling (`0.7073646063`) as a structural negative control | Concrete portable rational/PSD receipt standard (`attestation.json` / `submission.json`) |

## 4. Concrete Conversion Map to the `EF-002..EF-010` Certificate Queue

Ordered from cleanest immediate conversions (after `EF-COMPAT-001` / `EF-001`) to downstream extensions:

1. **EF-003 (Convert existing August Weil matrix into replayable certificates) - cleanest direct fit:**
   - Source modules: `weil_matrix.py`, `test_window_basics.py`, `check2_real_zeros.py`, `checks/rank_trace_lemma32.py`.
   - Step 3a (pure algebra, zero-free): formalize Lemma 3.2 (`rank(P) >= 2 tr P + 4 tr Q - 4b - ||P+Q||^2`) and the `NEW`/`simple_cert`/`distinct_cert`/`OLD` inequalities as exact Lean/rational linear-algebra theorems with rational Cholesky/LDL^T PSD witnesses for `P` and signature witnesses for `Q`.
   - Step 3b (rational taper and Poisson identity): replace float64 `taper_a` and `phihat` with certified interval/rational enclosures via LeanCert on a small window (starting at height-100 `zeta-lab` zeros, `d ~ 10..30`, before `T = 300, d = 184`).
2. **EF-002 (First nonzero prime-power term) - cleanest explicit-formula bridge:**
   - Source module: `check3_prime_side.py` (`nu_parts`, `mangoldt_upto`, `prime_side`, `drop_primes=True` negative control).
   - Path: choose support `a` slightly above `log 2` (`X = e^L in [2, 3)`) so `n = 2` is the sole active prime power, directly extending `EF-001B` (`a = 1/2`, zero prime powers).
3. **EF-005 (Test-function support vs. rigorous tail cost):**
   - Source modules: `weil_matrix.py` (`taper_phi`, `phihat`) + `check3_prime_side.py` (`M = 250.0` truncation).
   - Path: benchmark Hann-convolved boxcar (`O(|z|^-3)` decay) against `EF-001` compact polynomial `k_a(u) = (1 - u^2/a^2)^3` (`O(|z|^-4)` decay) for rigorous zero-tail cost in LeanCert.
4. **EF-009 (Synthetic and Davenport-Heilbronn negative controls):**
   - Source module: `check1_planted.py` (178 planted worlds + broken-bound control).
   - Path: export a compact rational fixture suite (`all doubled`, `every 4th -> pair`, `adversary lattice`, `dephased deep couples`, broken-bound control) to test that the formal certificate pipeline rejects off-line/multi-multiplicity worlds and mutated bounds.
5. **EF-006 (Reproduce published proportion-bound certificates):**
   - Target: replay Xu (`arXiv:2611.34546v3`) exact rational constants + `0.7073646063` second-order ceiling, and independently check `josusanmartin/riemann` Dec 13 `P = 20` certificate (`0.857560454520031`, 16 PSD blocks) once EF-003's rational PSD/Weil witness checker exists.
6. **EF-004, EF-007, EF-008, EF-010 (Infrastructure and generalizations):**
   - `EF-004` (LeanCert vs. Enclosure benchmark on `check3` digamma + `cos(tau log n)` integrand at `T = 100 / 300`);
   - `EF-007` (portable witness schema unifying `check1`, `check3`, and `attestation.json` / `submission.json`);
   - `EF-008` (Dirichlet L-functions) and `EF-010` (IEANTN-compatible receipts): queue strictly after `EF-001B`, `EF-002`, and `EF-003` pass kernel replay.
