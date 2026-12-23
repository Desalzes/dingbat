\p 19

/* Targeted higher-effort PARI/GP resolution:
 *  PART 1: Push ellrank effort 2 -> 6 on the only 2 remaining unresolved s=2
 *          rank-2 curves up to 100000: Cong[43289] and Cong[47273].
 *  PART 2: Recover all unresolved s=0 rank-2 curves in 1..100000 with the
 *          |Sha|=9 signature (2:1, 1:0, 3:1, 5:1, 7:1) (~42 curves) and push
 *          ellrank progressively through effort 2 -> 3 -> 4 to hunt for
 *          additional |Sha|=9 or |Sha|=25 hits.
 */

fmt_fac(n) =
{
  my(f = factor(n)[, 1], s = "");
  for(i = 1, #f,
    my(p = f[i]);
    if(i > 1, s = Str(s, " * "));
    s = Str(s, p, "(", p % 8, ")");
  );
  s;
};

is_sha9_sig(n) =
{
  if(n % 8 != 2, return(0));
  my(f = factor(n)[, 1]);
  if(#f != 4, return(0));
  my(c2 = 0, c1 = 0, c3 = 0, c5 = 0, c7 = 0);
  for(i = 1, 4,
    my(p = f[i], r = p % 8);
    if(p == 2, c2++,
      if(r == 1, c1++,
        if(r == 3, c3++,
          if(r == 5, c5++, c7++))));
  );
  (c2 == 1 && c1 == 0 && c3 == 1 && c5 == 1 && c7 == 1);
};

{
/* =========================================================================
 * PART 1: Resolve Cong[43289] and Cong[47273] (effort 2 -> 6)
 * ========================================================================= */
printf("=== PART 1: Deep Resolution of Remaining s=2 Curves (Cong[43289], Cong[47273]) ===\n");
s2_targets = [43289, 47273];
for(i = 1, #s2_targets,
  my(n = s2_targets[i], t0 = getwalltime());
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(N = ellglobalred(En)[1]);
  my(ar = ellanalyticrank(En));
  my(Lstar = ar[2] / 2);
  my(bsd = ellbsd(En));
  my(res, pts = [], eff_used = 2);

  for(eff = 2, 6,
    eff_used = eff;
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );

  my(dt = getwalltime() - t0);
  printf("Cong[%d] | N=%d | fac=%s | eff=%d | time=%d ms\n",
         n, N, fmt_fac(n), eff_used, dt);
  if(#pts >= 2,
    pts = iferr(ellsaturation(En, pts[1..2], 50), err, pts[1..2]);
    my(reg = matdet(ellheightmatrix(En, pts)));
    my(sha_an = Lstar / (bsd * reg));
    my(h1 = ellheight(En, pts[1]), h2 = ellheight(En, pts[2]));
    printf("  RESOLVED 2/2 | L''(1)/2!=%.6f | ellbsd=%.6f | R=%.6f | Sha_an=%.10f (err=%.2e)\n",
           Lstar, bsd, reg, sha_an, abs(sha_an - round(sha_an)));
    printf("  bounds=[%d,%d], s=%d | h=(%.3f, %.3f)\n", res[1], res[2], res[3], h1, h2);
    printf("  P1 = %Ps\n  P2 = %Ps\n", pts[1], pts[2]);
  ,
    my(R_sha4 = (Lstar / bsd) / 4, R_sha16 = (Lstar / bsd) / 16);
    printf("  UNRESOLVED %d/2 | bounds=[%d,%d], s=%d | L''/2! / bsd = %.4f (R@Sha4=%.2f, R@Sha16=%.2f)\n",
           #pts, res[1], res[2], res[3], Lstar / bsd, R_sha4, R_sha16);
    if(#pts == 1,
      my(h1 = ellheight(En, pts[1]));
      printf("  P1 (h=%.3f) = %Ps | implied h(P2) >= %.2f (@Sha=4), %.2f (@Sha=16)\n",
             h1, pts[1], R_sha4 / h1, R_sha16 / h1);
    );
  );
);

/* =========================================================================
 * PART 2: Filter (2:1, 1:0, 3:1, 5:1, 7:1) rank-2 curves via Tunnell sieve
 * ========================================================================= */
t_sieve = getwalltime();
NMAX = 100000;
MMAX = NMAX \ 2;
C = vector(MMAX, k, 0);
D = vector(MMAX, k, 0);

/* Only need even n (n = 2*m, m odd) for signature (2:1, 1:0, 3:1, 5:1, 7:1) */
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

sig_cands = List();
forstep(n = 2, NMAX, 8,
  if(!issquarefree(n), next);
  if(2 * C[n \ 2] != D[n \ 2], next);
  if(is_sha9_sig(n), listput(sig_cands, n));
);
printf("\n=== PART 2: |Sha|=9 Signature (2:1, 1:0, 3:1, 5:1, 7:1) Deep Hunt ===\n");
printf("Even Tunnell sieve done in %d ms | Total Tunnell hits with signature: %d\n",
       getwalltime() - t_sieve, #sig_cands);

/* Identify the unresolved s=0 subset at effort 0..1 */
unres_list = List();
already_res = 0;
for(i = 1, #sig_cands,
  my(n = sig_cands[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res, pts = []);
  for(eff = 0, 1,
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );
  if(#pts >= 2,
    already_res++;
  ,
    if(res[3] == 0,
      listput(unres_list, [n, En, #pts, res[1], res[2], res[3]]);
    );
  );
);
printf("Baseline eff 0..1: %d already resolved, %d unresolved (s=0) queued for deep effort 2..4\n",
       already_res, #unres_list);

/* Progressive deep pass: eff = 2, then eff = 3, then eff = 4 (with 650s budget) */
t_deep = getwalltime();
resolved_flag = vector(#unres_list, k, 0);
sha1_hits = 0;
sha9p_hits = List();
sha4_hits = List();
still_unres = List();
last_pts = vector(#unres_list, k, []);
last_bounds = vector(#unres_list, k, [0, 2, 0]);

for(eff = 2, 4,
  if(getwalltime() - t_deep > 650000,
    printf("Time budget reached before eff=%d; stopping deep pass cleanly.\n", eff);
    break;
  );
  my(n_rem = 0, n_new = 0, t_e = getwalltime());
  for(i = 1, #unres_list, if(!resolved_flag[i], n_rem++));
  if(n_rem == 0, break);
  printf("\n--- Running eff=%d on %d remaining curves ---\n", eff, n_rem);

  for(i = 1, #unres_list,
    if(resolved_flag[i], next);
    if(getwalltime() - t_deep > 700000,
      printf("Time budget reached mid-eff=%d at curve %d/%d; stopping.\n", eff, i, #unres_list);
      break;
    );
    my(n = unres_list[i][1], En = unres_list[i][2], tc = getwalltime());
    my(res = ellrank(En, eff));
    my(pts = res[4]);
    last_pts[i] = pts;
    last_bounds[i] = [res[1], res[2], res[3]];

    if(#pts >= 2,
      resolved_flag[i] = 1;
      n_new++;
      my(ar = ellanalyticrank(En));
      my(Lstar = ar[2] / 2);
      my(bsd = ellbsd(En));
      pts = iferr(ellsaturation(En, pts[1..2], 50), err, pts[1..2]);
      my(reg = matdet(ellheightmatrix(En, pts)));
      my(sha_an = Lstar / (bsd * reg));
      my(k = round(sqrt(max(0.0, sha_an))));
      my(h1 = ellheight(En, pts[1]), h2 = ellheight(En, pts[2]));
      my(dt = getwalltime() - tc);

      if(k >= 3 && abs(sha_an - k^2) < 1e-4,
        listput(sha9p_hits, [n, k^2, sha_an, reg, h1, h2, pts[1], pts[2], eff]);
        printf("  *** [|Sha|=%d HIT] Cong[%d] (eff=%d, %d ms): Sha_an=%.6f, R=%.4f, h=(%.2f, %.2f) | %s\n",
               k^2, n, eff, dt, sha_an, reg, h1, h2, fmt_fac(n));
      ,
        if(k == 2 && abs(sha_an - 4) < 1e-4,
          listput(sha4_hits, [n, sha_an, reg, h1, h2, eff]);
          printf("  [|Sha|=4 HIT] Cong[%d] (eff=%d, %d ms): Sha_an=%.6f, R=%.4f, h=(%.2f, %.2f)\n",
                 n, eff, dt, sha_an, reg, h1, h2);
        ,
          sha1_hits++;
          printf("  [|Sha|=1] Cong[%d] (eff=%d, %d ms): Sha_an=%.6f, R=%.4f, h=(%.2f, %.2f)\n",
                 n, eff, dt, sha_an, reg, h1, h2);
        );
      );
    );
  );
  printf("--- Completed eff=%d in %d ms: newly resolved = %d ---\n",
         eff, getwalltime() - t_e, n_new);
);

/* Summarize remaining unresolved curves with analytic BSD target */
for(i = 1, #unres_list,
  if(!resolved_flag[i],
    my(n = unres_list[i][1], En = unres_list[i][2]);
    my(ar = ellanalyticrank(En));
    my(Lstar = ar[2] / 2, bsd = ellbsd(En));
    my(R_sha1 = Lstar / bsd);
    my(pts = last_pts[i], b = last_bounds[i]);
    my(h1 = if(#pts >= 1, ellheight(En, pts[1]), 0.0));
    listput(still_unres, [n, #pts, b[1], b[2], b[3], R_sha1, h1, fmt_fac(n)]);
  );
);

printf("\n=== PART 2 SUMMARY (total deep time: %d ms) ===\n", getwalltime() - t_deep);
printf("Queued: %d | Newly resolved: %d (|Sha|=1: %d, |Sha|=4: %d, |Sha|>=9: %d) | Still unresolved: %d\n",
       #unres_list, sha1_hits + #sha4_hits + #sha9p_hits, sha1_hits, #sha4_hits, #sha9p_hits, #still_unres);

if(#sha9p_hits > 0,
  printf("\n--- New |Sha| >= 9 Hits (%d total) ---\n", #sha9p_hits);
  for(j = 1, #sha9p_hits,
    my(r = sha9p_hits[j]);
    printf("  Cong[%d] | |Sha|=%d (%.8f) | eff=%d | R=%.4f | h=(%.3f, %.3f) | %s\n",
           r[1], r[2], r[3], r[9], r[4], r[5], r[6], fmt_fac(r[1]));
    printf("    P1 = %Ps\n    P2 = %Ps\n", r[7], r[8]);
  );
);

if(#still_unres > 0,
  printf("\n--- Still Unresolved (%d total; R_target = L''(1)/(2*ellbsd)) ---\n", #still_unres);
  for(j = 1, #still_unres,
    my(r = still_unres[j]);
    if(r[7] > 0,
      printf("  Cong[%5d] | %d/2 | b=[%d,%d] s=%d | R_sha1=%7.2f | h1=%5.2f | min_h2@1=%5.1f (@9=%4.1f) | %s\n",
             r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[6] / r[7], r[6] / (9 * r[7]), r[8]);
    ,
      printf("  Cong[%5d] | %d/2 | b=[%d,%d] s=%d | R_sha1=%7.2f | h1=N/A | %s\n",
             r[1], r[2], r[3], r[4], r[5], r[6], r[8]);
    );
  );
);
}
quit;
