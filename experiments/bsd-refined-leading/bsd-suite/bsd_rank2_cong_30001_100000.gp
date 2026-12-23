\p 19

/* Sweep squarefree congruent-number curves E_n: y^2 = x^3 - n^2*x
 * for 30001 <= n <= 100000 with analytic rank >= 2, verify BSD leading
 * coefficient, and hunt for nontrivial |Sha| > 1 (especially |Sha| >= 9)
 * and any rank >= 4 congruent-number curves.
 *
 * Uses Tunnell's exact ternary-form criterion to pre-filter L(E_n, 1) = 0
 * before invoking ellanalyticrank and ellrank.
 */

{
NMAX = 100000;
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

/* Sanity check Tunnell sieve on 1..5000 (241), 5001..10000 (212), 10001..30000 (766) */
check_5k = 0;
check_10k = 0;
check_30k = 0;
cands = List();
for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 1 && r8 != 2 && r8 != 3, next);
  if(!issquarefree(n), next);
  my(is_zero = if(n % 2 == 1, 2 * A[n] == B[n], 2 * C[n \ 2] == D[n \ 2]));
  if(is_zero,
    if(n <= 5000, check_5k++,
      if(n <= 10000, check_10k++,
        if(n <= 30000, check_30k++, listput(cands, n));
      );
    );
  );
);
printf("Tunnell sieve done in %d ms | Sanity: <=5k: %d, 5k..10k: %d, 10k..30k: %d | Targets (30001..100000): %d candidates\n",
       getwalltime() - t_sieve, check_5k, check_10k, check_30k, #cands);

t0 = getwalltime();
total_r2 = 0;
total_r4 = 0;
resolved = 0;
sq_ok = 0;
max_sq_err = 0.0;
cnt_sha1 = 0;
cnt_sha4 = 0;
cnt_sha9p = 0;
sha4_hits = List();
sha9p_hits = List();
r4_hits = List();
non_sq = List();
unresolved = List();
selmer_excess = List();

for(i = 1, #cands,
  my(n = cands[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(N = ellglobalred(En)[1]);
  my(ar = ellanalyticrank(En));

  if(ar[1] >= 4,
    total_r4++;
    my(Lstar4 = ar[2] / ar[1]!);
    my(bsd4 = ellbsd(En));
    my(res4 = ellrank(En, 1));
    my(pts4 = res4[4]);
    my(reg4 = -1.0, sha4 = -1.0);
    if(#pts4 >= ar[1],
      pts4 = pts4[1..ar[1]];
      pts4 = iferr(ellsaturation(En, pts4, 30), err, pts4);
      reg4 = matdet(ellheightmatrix(En, pts4));
      sha4 = Lstar4 / (bsd4 * reg4);
    );
    listput(r4_hits, [n, N, ar[1], Lstar4, bsd4, #pts4, res4[1], res4[2], pts4, reg4, sha4]);
    printf("  *** [RANK >= 4 HIT] Cong[%d] (N=%d): r_an=%d, L*/r!=%.5f, pts=%d, bounds=[%d,%d], R=%.4f, Sha_an=%.6f\n",
           n, N, ar[1], Lstar4, #pts4, res4[1], res4[2], reg4, sha4);
    next;
  );
  if(ar[1] != 2, next);
  total_r2++;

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
      if(k == 1,
        cnt_sha1++;
      ,
        my(h1 = ellheight(En, pts[1]), h2 = ellheight(En, pts[2]));
        if(k == 2,
          cnt_sha4++;
          listput(sha4_hits, [sha_an, n, N, Lstar, reg, bsd_base * reg, h1, h2]);
          printf("  [|Sha|=4 HIT] Cong[%d] (N=%d): Sha_an=%.6f, R=%.4f, h=(%.2f, %.2f)\n",
                 n, N, sha_an, reg, h1, h2);
        ,
          cnt_sha9p++;
          listput(sha9p_hits, [sha_an, n, N, Lstar, reg, bsd_base * reg, h1, h2, pts]);
          printf("  *** [|Sha|=%d HIT] Cong[%d] (N=%d): Sha_an=%.6f, R=%.4f, h=(%.2f, %.2f)\n",
                 k^2, n, N, sha_an, reg, h1, h2);
        );
      );
    ,
      listput(non_sq, [sha_an, n, N, Lstar, reg, bsd_base * reg]);
    );
  ,
    listput(unresolved, [n, N, Lstar, #pts, res[1], res[2]]);
    if(res[2] > 2,
      listput(selmer_excess, [n, N, Lstar, #pts, res[1], res[2]]);
      printf("  [2-SELMER EXCESS] Cong[%d] (N=%d): pts=%d/2, bounds=[%d,%d]\n",
             n, N, #pts, res[1], res[2]);
    );
  );

  if(i % 100 == 0,
    printf("Progress: %d/%d candidates (%d ms) | r2=%d, r>=4=%d, res=%d, sha4=%d, sha>=9=%d, unres=%d\n",
           i, #cands, getwalltime() - t0, total_r2, total_r4, resolved, cnt_sha4, cnt_sha9p, #unresolved);
  );
);

dt = getwalltime() - t0;

if(#sha4_hits > 0,
  my(s4v = vecsort(Vec(sha4_hits), 2));
  printf("\n=== |Sha| = 4 Hits (%d total) ===\n", #s4v);
  printf("%8s | %13s | %10s | %10s | %11s | %10s\n",
         "n", "Conductor", "L''(1)/2!", "Regulator", "h(P1),h(P2)", "Sha_an");
  printf("%s\n", concat(vector(76, j, "-")));
  for(j = 1, #s4v,
    my(row = s4v[j]);
    printf("%8d | %13d | %10.5f | %10.5f | %5.2f,%5.2f | %10.6f\n",
           row[2], row[3], row[4], row[5], row[7], row[8], row[1]);
  );
);

if(#non_sq > 0,
  my(nsv = vecsort(Vec(non_sq), 1, 4));
  printf("\nNon-square ratios (likely unsaturation index > 1): %d total\n", #nsv);
  for(j = 1, min(20, #nsv),
    my(row = nsv[j]);
    printf("  Cong[%d] | N=%d | L''/2!=%.5f | R=%.5f | Ratio=%.6f\n",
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

if(#sha9p_hits > 0,
  my(sv = vecsort(Vec(sha9p_hits), [1, 2], 4));
  printf("\n=== High |Sha| >= 9 Hits (%d total) ===\n", #sv);
  printf("%8s | %13s | %10s | %10s | %10s | %10s\n",
         "n", "Conductor", "L''(1)/2!", "Regulator", "BSD_base*R", "Sha_an");
  printf("%s\n", concat(vector(75, j, "-")));
  for(j = 1, #sv,
    my(row = sv[j]);
    printf("%8d | %13d | %10.5f | %10.5f | %10.5f | %10.6f\n",
           row[2], row[3], row[4], row[5], row[6], row[1]);
    printf("    P1 (h=%.3f) = %Ps\n    P2 (h=%.3f) = %Ps\n",
           row[7], row[9][1], row[8], row[9][2]);
  );
);

if(#r4_hits > 0,
  printf("\n=== Rank >= 4 Hits (%d total) ===\n", #r4_hits);
  for(j = 1, #r4_hits,
    my(row = r4_hits[j]);
    printf("  Cong[%d] | N=%d | r_an=%d | L*/r!=%.5f | bsd_base=%.6f | pts=%d | bounds=[%d,%d] | R=%.5f | Sha_an=%.6f\n",
           row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[10], row[11]);
    for(p = 1, #row[9], printf("    P%d = %Ps\n", p, row[9][p]));
  );
);

printf("\n=== CM Congruent-Number Rank >= 2 Sweep (squarefree 30001 <= n <= 100000) ===\n");
printf("Rank-2 found: %d | Rank>=4 found: %d | Resolved 2/2: %d | Unresolved: %d | Time: %d ms\n",
       total_r2, total_r4, resolved, #unresolved, dt);
printf("Square-Sha verified: %d/%d (max |Sha_an - k^2| = %.2e) | Non-square/unsat: %d\n",
       sq_ok, resolved, max_sq_err, #non_sq);
printf("Distribution: |Sha|=1: %d | |Sha|=4: %d | |Sha|>=9: %d\n",
       cnt_sha1, cnt_sha4, cnt_sha9p);
}
quit;
