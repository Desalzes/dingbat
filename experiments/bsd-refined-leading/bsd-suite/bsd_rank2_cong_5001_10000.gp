\p 19

/* Sweep squarefree congruent-number curves E_n: y^2 = x^3 - n^2*x
 * for 5001 <= n <= 10000 with analytic rank >= 2, verify BSD leading
 * coefficient, and hunt for nontrivial |Sha| > 1 (4, 9, 16, ...).
 *
 * Uses Tunnell's exact ternary-form criterion to pre-filter L(E_n, 1) = 0
 * in < 0.5 s before invoking ellanalyticrank and ellrank.
 */

{
NMAX = 10000;
MMAX = NMAX \ 2;

t_sieve = getwalltime();
A = vector(NMAX, k, 0);
B = vector(NMAX, k, 0);
C = vector(MMAX, k, 0);
D = vector(MMAX, k, 0);

/* Odd n: A_n = #{2x^2 + y^2 + 32z^2 = n}, B_n = #{2x^2 + y^2 + 8z^2 = n} */
for(x = 0, sqrtint(NMAX \ 2),
  my(wx = if(x == 0, 1, 2), x2 = 2 * x^2);
  for(y = 0, sqrtint(NMAX - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((NMAX - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        B[v] += wxy * wz;
        if(z % 2 == 0, A[v] += wxy * wz);
      );
    );
  );
);

/* Even n = 2m (m odd): C_m = #{4x^2 + y^2 + 32z^2 = m}, D_m = #{4x^2 + y^2 + 8z^2 = m} */
for(x = 0, sqrtint(MMAX \ 4),
  my(wx = if(x == 0, 1, 2), x2 = 4 * x^2);
  for(y = 0, sqrtint(MMAX - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((MMAX - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        D[v] += wxy * wz;
        if(z % 2 == 0, C[v] += wxy * wz);
      );
    );
  );
);

/* Sanity check Tunnell sieve on 1 <= n <= 5000 (should match 241 rank-2 curves) */
check_5k = 0;
cands = List();
for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 1 && r8 != 2 && r8 != 3, next);
  if(!issquarefree(n), next);
  my(is_zero = if(n % 2 == 1, 2 * A[n] == B[n], 2 * C[n \ 2] == D[n \ 2]));
  if(is_zero,
    if(n <= 5000, check_5k++, listput(cands, n));
  );
);
printf("Tunnell sieve done in %d ms | Sanity check (n<=5000): %d hits | Targets (5001..10000): %d candidates\n",
       getwalltime() - t_sieve, check_5k, #cands);

t0 = getwalltime();
total_r2 = 0;
total_r4 = 0;
resolved = 0;
sq_ok = 0;
max_sq_err = 0.0;
sha_hits = List();
non_sq = List();
unresolved = List();
selmer_excess = List();

for(i = 1, #cands,
  my(n = cands[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(ar = ellanalyticrank(En));
  if(ar[1] >= 4,
    total_r4++;
    printf("[RANK >= 4 HIT] Cong[%d]: r_an = %d, N = %d\n", n, ar[1], ellglobalred(En)[1]);
    next;
  );
  if(ar[1] != 2, next);
  total_r2++;

  my(N = ellglobalred(En)[1]);
  my(Lstar = ar[2] / 2);
  my(bsd_base = ellbsd(En));

  my(res, pts = []);
  for(eff = 0, 1,
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );

  if(#pts >= 2,
    resolved++;
    pts = pts[1..2];
    pts = iferr(ellsaturation(En, pts, 30), err, pts);
    my(reg = matdet(ellheightmatrix(En, pts)));
    my(sha_an = Lstar / (bsd_base * reg));
    my(k = round(sqrt(max(0.0, sha_an))));
    my(err = abs(sha_an - k^2));

    if(err < 1e-4,
      sq_ok++;
      if(err > max_sq_err, max_sq_err = err);
      if(k >= 2,
        listput(sha_hits, [sha_an, n, N, Lstar, reg, bsd_base * reg, pts]);
        printf("  [|Sha|=%d HIT] Cong[%d] (N=%d): Sha_an=%.6f, R=%.4f\n",
               k^2, n, N, sha_an, reg);
      );
    ,
      listput(non_sq, [sha_an, n, N, Lstar, reg, bsd_base * reg, pts]);
    );
  ,
    listput(unresolved, [n, N, Lstar, #pts, res[1], res[2]]);
    if(res[2] > 2,
      listput(selmer_excess, [n, N, Lstar, #pts, res[1], res[2]]);
      printf("  [2-SELMER EXCESS] Cong[%d] (N=%d): pts=%d/2, bounds=[%d,%d]\n",
             n, N, #pts, res[1], res[2]);
    );
  );

  if(i % 50 == 0,
    printf("Progress: %d/%d candidates (%d ms) | r2=%d, resolved=%d, sha>1=%d, unres=%d\n",
           i, #cands, getwalltime() - t0, total_r2, resolved, #sha_hits, #unresolved);
  );
);

dt = getwalltime() - t0;
printf("\n=== CM Congruent-Number Rank-2 Sweep (squarefree 5001 <= n <= 10000) ===\n");
printf("Rank-2 found: %d | Rank>=4 found: %d | Resolved 2/2: %d | Unresolved: %d | Time: %d ms\n",
       total_r2, total_r4, resolved, #unresolved, dt);
printf("Square-Sha verified: %d/%d (max |Sha_an - k^2| = %.2e) | Non-square/unsat: %d\n",
       sq_ok, resolved, max_sq_err, #non_sq);

printf("\nNontrivial |Sha|_an > 1 hits: %d total\n", #sha_hits);
if(#sha_hits > 0,
  my(shav = vecsort(Vec(sha_hits), [1, 3], 4));
  printf("%8s | %11s | %11s | %10s | %11s | %10s\n",
         "n", "Conductor", "L''(1)/2!", "Regulator", "BSD_base*R", "Sha_an");
  printf("%s\n", concat(vector(76, j, "-")));
  for(j = 1, #shav,
    my(row = shav[j]);
    printf("%8d | %11d | %11.5f | %10.5f | %11.5f | %10.6f\n",
           row[2], row[3], row[4], row[5], row[6], row[1]);
    printf("    P1 (h=%.3f) = %Ps\n    P2 (h=%.3f) = %Ps\n",
           ellheight(ellchangecurve(ellinit([0,0,0,-row[2]^2,0]), ellglobalred(ellinit([0,0,0,-row[2]^2,0]))[2]), row[7][1]),
           row[7][1],
           ellheight(ellchangecurve(ellinit([0,0,0,-row[2]^2,0]), ellglobalred(ellinit([0,0,0,-row[2]^2,0]))[2]), row[7][2]),
           row[7][2]);
  );
);

if(#non_sq > 0,
  my(nsv = vecsort(Vec(non_sq), 1, 4));
  printf("\nNon-square ratios (likely unsaturation index > 1): %d total\n", #nsv);
  printf("%8s | %11s | %11s | %10s | %10s\n",
         "n", "Conductor", "L''(1)/2!", "Regulator", "Ratio");
  printf("%s\n", concat(vector(62, j, "-")));
  for(j = 1, min(20, #nsv),
    my(row = nsv[j]);
    printf("%8d | %11d | %11.5f | %10.5f | %10.6f\n",
           row[2], row[3], row[4], row[5], row[1]);
  );
);

if(#selmer_excess > 0,
  printf("\nUnresolved with 2-Selmer excess (bounds[2] > 2 -> likely |Sha|[2] != 0): %d total\n", #selmer_excess);
  for(j = 1, #selmer_excess,
    my(row = selmer_excess[j]);
    printf("  Cong[%d] | N=%d | L''/2!=%.5f | pts=%d/2 | bounds=[%d,%d]\n",
           row[1], row[2], row[3], row[4], row[5], row[6]);
  );
);

if(#unresolved > 0,
  printf("\nAll unresolved at effort <= 1: %d total (showing up to 25):\n", #unresolved);
  printf("%8s | %11s | %11s | %3s | %8s\n", "n", "Conductor", "L''(1)/2!", "Pts", "Bounds");
  printf("%s\n", concat(vector(53, j, "-")));
  for(j = 1, min(25, #unresolved),
    my(row = unresolved[j]);
    printf("%8d | %11d | %11.5f | %3d | [%d, %d]\n",
           row[1], row[2], row[3], row[4], row[5], row[6]);
  );
);
}
quit;
