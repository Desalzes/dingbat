\p 19

/* Inspect the 8 notable non-(p1*p2 with p_i = 1 mod 8) odd rank-2 |Sha|>=4
 * curves (1 <= n <= 100000) under n -> 2n:
 *   - 6 curves that jump to |Sha(E_{2n})| >= 16:
 *       * 2 with r=1, |Sha|=16, (b2=1, s=4) [s_2 increases 4 -> 5]
 *       * 2 with r=0, |Sha|=16, (b2=2, s=0) [s_2 drops 4 -> 2, Sha[2^inf] = (Z/4Z)^2]
 *       * 2 with r=0, |Sha|=16, (b2=0, s=4) [s_2 preserved at 4]
 *   - 2 curves that jump in rank from r=2 to r=3 (|Sha|=1, b2=3, s=0).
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

is_p1p2_mod8(n) =
{
  my(f = factor(n)[, 1]);
  #f == 2 && f[1] % 8 == 1 && f[2] % 8 == 1;
};

analyze_detail(n, tunnell_zero) =
{
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(g0 = ellglobalred(E0));
  my(En = ellchangecurve(E0, g0[2]));
  my(cprod = g0[3]);
  my(bsd = ellbsd(En));
  my(om = bsd * 16.0 / cprod);
  my(r, Lstar);

  if(!tunnell_zero,
    r = 0;
    Lstar = elllseries(En, 1);
    if(abs(Lstar) < 1e-6,
      my(ar = ellanalyticrank(En));
      r = ar[1]; Lstar = ar[2] / r!;
    );
  ,
    my(ar = ellanalyticrank(En));
    r = ar[1]; Lstar = ar[2] / r!;
  );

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
  [r, resolved, sha_int, sha_an, reg, rmin, rmax, s, s2, Lstar, bsd, cprod, om, hts, eff_used];
};

print_hit(tag, n, a, b) =
{
  printf("------------------------------------------------------------------------\n");
  printf("[%s] Cong[%d] -> Cong[%d] | n mod 8 = %d | omega(n) = %d | %s\n",
         tag, n, 2 * n, n % 8, omega(n), fmt_fac(n));
  printf("  E_n   : r=%d | Sha=%d (an=%.6f) | (b2,s)=(%d,%d) s2=%d | R=%.4f | L*=%.6f | BSD=%.6f | c=%d | Om=%.6f\n",
         a[1], a[3], a[4], a[7], a[8], a[9], a[5], a[10], a[11], a[12], a[13]);
  if(#a[14] > 0, printf("          gen heights(E_n)  = %s\n", Str(vector(#a[14], j, Strprintf("%.3f", a[14][j])))));
  printf("  E_2n  : r=%d | Sha=%d (an=%.6f) | (b2,s)=(%d,%d) s2=%d | R=%.4f | L*=%.6f | BSD=%.6f | c=%d | Om=%.6f\n",
         b[1], b[3], b[4], b[7], b[8], b[9], b[5], b[10], b[11], b[12], b[13]);
  if(#b[14] > 0, printf("          gen heights(E_2n) = %s\n", Str(vector(#b[14], j, Strprintf("%.3f", b[14][j])))));
};

{
NMAX = 100000;
t0 = getwalltime();

A = vector(NMAX, k, 0);
B = vector(NMAX, k, 0);
C = vector(NMAX, k, 0);
D = vector(NMAX, k, 0);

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

for(x = 0, sqrtint(NMAX \ 4),
  my(wx = if(x == 0, 1, 2), x2 = 4 * x^2);
  for(y = 0, sqrtint(NMAX - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((NMAX - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        D[v] += wxy * wz;
        if(z % 2 == 0, C[v] += wxy * wz);
      );
    );
  );
);

/* Restrict to non-(p1*p2 with p_i = 1 mod 8) right away */
odd_other = List();
for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 1 && r8 != 3, next);
  if(!issquarefree(n), next);
  if(is_p1p2_mod8(n), next);
  if(2 * A[n] == B[n], listput(odd_other, n));
);
printf("Tunnell sieve done in %d ms | Non-p1p2 odd L(E_n,1)=0 candidates: %d\n",
       getwalltime() - t0, #odd_other);

t1 = getwalltime();
cands_s4 = List();
for(i = 1, #odd_other,
  my(n = odd_other[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(En, 0));
  if(res[2] + res[3] >= 4, listput(cands_s4, n));
);
printf("Stage 1 done in %d ms | Non-p1p2 odd s_2 >= 4 candidates: %d\n\n",
       getwalltime() - t1, #cands_s4);

t2 = getwalltime();
hits_r1_sha16 = List();
hits_r0_b2_sha16 = List();
hits_r0_s4_sha16 = List();
hits_r3 = List();
other_resolved = 0;

for(i = 1, #cands_s4,
  my(n = cands_s4[i]);
  my(a = analyze_detail(n, 1));
  if(a[1] != 2 || !a[2] || a[3] < 4, next);
  other_resolved++;

  my(tz2 = (2 * C[n] == D[n]));
  my(b = analyze_detail(2 * n, tz2));
  if(!b[2], next);

  if(b[1] == 1 && b[3] >= 16,
    listput(hits_r1_sha16, [n, a, b]);
  , if(b[1] == 0 && b[3] >= 16 && b[7] == 2 && b[8] == 0,
    listput(hits_r0_b2_sha16, [n, a, b]);
  , if(b[1] == 0 && b[3] >= 16,
    listput(hits_r0_s4_sha16, [n, a, b]);
  , if(b[1] >= 3,
    listput(hits_r3, [n, a, b]);
  ))));
);

printf("Resolved %d non-p1p2 odd rank-2 |Sha|>=4 curves in %d ms\n\n",
       other_resolved, getwalltime() - t2);

printf("=== 1. r=2 Sha=4 -> r=1 Sha=16 (b2=1, s=4, s2=5) [%d hits] ===\n", #hits_r1_sha16);
for(j = 1, #hits_r1_sha16, print_hit("r1_s2=5_Sha16", hits_r1_sha16[j][1], hits_r1_sha16[j][2], hits_r1_sha16[j][3]));

printf("\n=== 2. r=2 Sha=4 -> r=0 Sha=16 (b2=2, s=0, s2=2 -> (Z/4Z)^2) [%d hits] ===\n", #hits_r0_b2_sha16);
for(j = 1, #hits_r0_b2_sha16, print_hit("r0_b2=2_Sha16", hits_r0_b2_sha16[j][1], hits_r0_b2_sha16[j][2], hits_r0_b2_sha16[j][3]));

printf("\n=== 3. r=2 Sha=4 -> r=0 Sha=16 (b2=0, s=4, s2=4 -> (Z/2Z)^4) [%d hits] ===\n", #hits_r0_s4_sha16);
for(j = 1, #hits_r0_s4_sha16, print_hit("r0_s4_Sha16", hits_r0_s4_sha16[j][1], hits_r0_s4_sha16[j][2], hits_r0_s4_sha16[j][3]));

printf("\n=== 4. r=2 Sha=4 -> r=3 Sha=1 (b2=3, s=0) [%d hits] ===\n", #hits_r3);
for(j = 1, #hits_r3, print_hit("r2->r3_Sha1", hits_r3[j][1], hits_r3[j][2], hits_r3[j][3]));
}
quit;
