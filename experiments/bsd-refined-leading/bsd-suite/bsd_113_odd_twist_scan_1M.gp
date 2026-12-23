\p 15

/* Scaled scan over ALL squarefree 3-prime {1, 1, 3} mod 8 congruent-number
 * curves n = p1 * p2 * q in (250000, 1000000] (p1 < p2 = 1 mod 8, q = 3 mod 8)
 * under the n -> 2n twist (2n = 6 mod 8, root number -1, odd rank on E_{2n}).
 *
 * Targets:
 *   - Rank-1 |Sha(E_{2n})| >= 64 (and >= 36 for mixed odd-primary hits)
 *   - Rank-3 |Sha(E_{2n})| >= 16 (and all rank >= 3 hits, plus any s_2 >= 7)
 *   - Full E_n -> E_{2n} BSD resolution on every high-Sha / rank>=3 Sha>=16 /
 *     unresolved hit, with live stdout logging as hits are discovered.
 */

inc_map(~M, k) =
{
  if(mapisdefined(M, k), mapput(M, k, mapget(M, k) + 1), mapput(M, k, 1));
};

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

resolve_curve(n) =
{
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(g0 = ellglobalred(E0));
  my(En = ellchangecurve(E0, g0[2]));
  my(cprod = g0[3]);
  my(bsd = ellbsd(En));
  my(ar = ellanalyticrank(En));
  my(r = ar[1], Lstar = ar[2] / r!);

  my(res = ellrank(En, 0));
  my(pts = res[4], eff_used = 0);
  if(r > 0 && #pts < r,
    for(eff = 1, 2,
      eff_used = eff;
      res = ellrank(En, eff);
      pts = res[4];
      if(#pts >= r, break);
    );
  );

  my(rmin = res[1], rmax = res[2], s = res[3], s2 = rmax + s);
  my(reg = -1.0, sha_an = -1.0, sha_int = -1, resolved = 0, hts = []);
  if(r == 0,
    resolved = 1;
    reg = 1.0;
    sha_an = Lstar / bsd;
    my(k = round(sqrt(max(0.0, sha_an))));
    if(abs(sha_an - k^2) < 1e-2, sha_int = k^2);
  ,
    if(#pts >= r,
      resolved = 1;
      pts = iferr(ellsaturation(En, pts[1..r], 50), err, pts[1..r]);
      reg = matdet(ellheightmatrix(En, pts));
      hts = vector(r, j, ellheight(En, pts[j]));
      sha_an = Lstar / (bsd * reg);
      my(k = round(sqrt(max(0.0, sha_an))));
      if(abs(sha_an - k^2) < 1e-2, sha_int = k^2);
    );
  );
  [r, resolved, sha_int, sha_an, reg, rmin, rmax, s, s2, Lstar, bsd, cprod, hts, eff_used];
};

{
NMIN = 250000;
NMAX = 1000000;
t0 = getwalltime();

/* Generate all squarefree n = p1 * p2 * q in (NMIN, NMAX] */
p1list = List();
qlist = List();
forprime(p = 3, NMAX \ (3 * 17),
  if(p % 8 == 1, listput(p1list, p));
  if(p % 8 == 3 && p <= NMAX \ (17 * 41), listput(qlist, p));
);
p1v = Vec(p1list);
qv = Vec(qlist);

all_113 = List();
for(iq = 1, #qv,
  my(q = qv[iq], lim = NMAX \ q);
  for(i = 1, #p1v,
    my(p1 = p1v[i]);
    if(p1 * p1 >= lim, break);
    for(j = i + 1, #p1v,
      my(p2 = p1v[j]);
      if(p1 * p2 > lim, break);
      my(n = p1 * p2 * q);
      if(n > NMIN, listput(all_113, n));
    );
  );
);
all_113 = vecsort(Vec(all_113));
printf("Generated %d squarefree {1, 1, 3} mod 8 curves in (%d, %d] in %d ms\n",
       #all_113, NMIN, NMAX, getwalltime() - t0);

/* Stage 1: Fast 2-Selmer screen on E_{2n} */
t1 = getwalltime();
s1_dist = Map();
cands_s5 = List();
for(i = 1, #all_113,
  my(n = all_113[i]);
  my(E0 = ellinit([0, 0, 0, -(2 * n)^2, 0]));
  my(E2 = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(E2, 0));
  my(b2 = res[2], s = res[3], s2 = b2 + s);
  inc_map(~s1_dist, Str("s2=", s2, " (b2=", b2, ",s=", s, ")"));
  if(s2 >= 5, listput(cands_s5, [n, b2, s, s2]));
  if(i % 500 == 0,
    printf("Stage 1 progress: %d / %d (%d ms) | s_2(E_2n) >= 5 hits: %d\n",
           i, #all_113, getwalltime() - t1, #cands_s5);
  );
);
printf("Stage 1 done in %d ms | Total {1,1,3} curves: %d | s_2(E_2n) >= 5 candidates: %d\n",
       getwalltime() - t1, #all_113, #cands_s5);

printf("\n--- Stage 1: E_{2n} 2-Selmer Distribution across ALL %d {1,1,3} curves ---\n", #all_113);
m1 = Mat(s1_dist);
r1 = vecsort(vector(matsize(m1)[1], j, [m1[j, 2], m1[j, 1]]), 1, 4);
for(j = 1, #r1, printf("  %5d | %s\n", r1[j][1], r1[j][2]));

/* Stage 2: Resolve all s_2(E_{2n}) >= 5 candidates */
t2 = getwalltime();
s2_dist = Map();
hits_r1_big = List();
hits_r3_big = List();
hits_r3_all = List();
hits_unres = List();

for(i = 1, #cands_s5,
  my(n = cands_s5[i][1]);
  my(b = resolve_curve(2 * n));
  my(r2 = b[1], res2 = b[2], sha2 = b[3], b2_2 = b[7], s_2 = b[8], s2_2 = b[9]);

  my(key = if(res2, Str("r=", r2, " Sha=", sha2, " (b2=", b2_2, ",s=", s_2, ")"),
                    Str("r=", r2, " UNRES (b2=", b2_2, ",s=", s_2, ")")));
  inc_map(~s2_dist, key);

  if(!res2,
    my(a = resolve_curve(n));
    listput(hits_unres, [n, a, b]);
    printf("  [LIVE UNRES] Cong[%7d]->[%7d] | E_2n: r=%d UNRES (b2=%d,s=%d) L*=%.4f | %s\n",
           n, 2 * n, r2, b2_2, s_2, b[10], fmt_fac(n));
  , if(r2 == 1 && sha2 >= 36,
    my(a = resolve_curve(n));
    listput(hits_r1_big, [n, a, b]);
    printf("  [LIVE R1-SHA] Cong[%7d]->[%7d] | E_n: r=%d Sha=%d (%d,%d) | E_2n: r=1 Sha=%d (%d,%d) R=%.3f | %s\n",
           n, 2 * n, a[1], a[3], a[7], a[8], sha2, b2_2, s_2, b[5], fmt_fac(n));
  , if(r2 >= 3,
    if(sha2 >= 16 || r2 >= 5 || s2_2 >= 7,
      my(a = resolve_curve(n));
      listput(hits_r3_big, [n, a, b]);
      printf("  [LIVE R3-BIG] Cong[%7d]->[%7d] | E_n: r=%d Sha=%d (%d,%d) | E_2n: r=%d Sha=%d (%d,%d) R=%.3f | %s\n",
             n, 2 * n, a[1], a[3], a[7], a[8], r2, sha2, b2_2, s_2, b[5], fmt_fac(n));
    ,
      /* Fast E_n Selmer check only for standard r=3 Sha=4 hits */
      my(E0n = ellinit([0, 0, 0, -n^2, 0]));
      my(En = ellchangecurve(E0n, ellglobalred(E0n)[2]));
      my(rn = ellrank(En, 0));
      listput(hits_r3_all, [n, [rn[2], rn[3]], b]);
    );
  )));

  if(i % 10 == 0,
    printf("Stage 2 progress: %d / %d (%d ms) | r1 Sha>=36: %d | r>=3 Sha>=16: %d | r3 Sha=4: %d | unres: %d\n",
           i, #cands_s5, getwalltime() - t2, #hits_r1_big, #hits_r3_big, #hits_r3_all, #hits_unres);
  );
);

printf("\n========================================================================\n");
printf("{1, 1, 3} MOD 8 SCAN SUMMARY (%d < n <= %d, Stage 2: %d ms)\n",
       NMIN, NMAX, getwalltime() - t2);
printf("========================================================================\n");
printf("Resolved %d candidates with s_2(E_2n) >= 5:\n", #cands_s5);
if(#s2_dist > 0,
  m2 = Mat(s2_dist);
  r2v = vecsort(vector(matsize(m2)[1], j, [m2[j, 2], m2[j, 1]]), 1, 4);
  for(j = 1, #r2v, printf("  %4d | %s\n", r2v[j][1], r2v[j][2]));
);

printf("\n--- Rank-1 |Sha(E_2n)| >= 36 Hits (%d) ---\n", #hits_r1_big);
for(j = 1, #hits_r1_big,
  my(n = hits_r1_big[j][1], a = hits_r1_big[j][2], b = hits_r1_big[j][3]);
  printf("  Cong[%7d]->[%7d] | E_n: r=%d Sha=%d (b2=%d,s=%d) | E_2n: r=%d Sha=%d (an=%.4f) (b2=%d,s=%d) R=%.3f | %s\n",
         n, 2 * n, a[1], a[3], a[7], a[8], b[1], b[3], b[4], b[7], b[8], b[5], fmt_fac(n));
);

printf("\n--- Rank >= 3 with |Sha(E_2n)| >= 16 or r >= 5 or s_2 >= 7 (%d) ---\n", #hits_r3_big);
for(j = 1, #hits_r3_big,
  my(n = hits_r3_big[j][1], a = hits_r3_big[j][2], b = hits_r3_big[j][3]);
  printf("  Cong[%7d]->[%7d] | E_n: r=%d Sha=%d (b2=%d,s=%d) | E_2n: r=%d Sha=%d (an=%.4f) (b2=%d,s=%d) R=%.3f | %s\n",
         n, 2 * n, a[1], a[3], a[7], a[8], b[1], b[3], b[4], b[7], b[8], b[5], fmt_fac(n));
);

printf("\n--- Rank-3 |Sha(E_2n)| = 4 Hits (%d) ---\n", #hits_r3_all);
for(j = 1, #hits_r3_all,
  my(n = hits_r3_all[j][1], en_sel = hits_r3_all[j][2], b = hits_r3_all[j][3]);
  printf("  Cong[%7d]->[%7d] | E_n: (b2=%d,s=%d) | E_2n: r=%d Sha=%d (b2=%d,s=%d) R=%.3f | %s\n",
         n, 2 * n, en_sel[1], en_sel[2], b[1], b[3], b[7], b[8], b[5], fmt_fac(n));
);

if(#hits_unres > 0,
  printf("\n--- Unresolved s_2(E_2n) >= 5 Hits (%d) ---\n", #hits_unres);
  for(j = 1, #hits_unres,
    my(n = hits_unres[j][1], a = hits_unres[j][2], b = hits_unres[j][3]);
    printf("  Cong[%7d]->[%7d] | E_n: r=%d Sha=%d (b2=%d,s=%d) | E_2n: r=%d UNRES (b2=%d,s=%d) L*=%.4f | %s\n",
           n, 2 * n, a[1], a[3], a[7], a[8], b[1], b[7], b[8], b[10], fmt_fac(n));
  );
);
}
quit;
