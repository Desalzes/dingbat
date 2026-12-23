\p 19

/* Deep 2-descent resolution (effort 2 -> 4) for the 11 rank-2 curves
 * that remained unresolved at effort <= 1 in bsd_rank2_sha_hunt.gp:
 *   - Non-CM 11a1 twist: D = -1544
 *   - CM congruent-number curves: n in [1858, 2273, 3017, 3433, 3593, 3778, 4481, 4793, 4843, 4889]
 */

resolve_r2(label, E) =
{
  my(t0 = getwalltime());
  my(N = ellglobalred(E)[1]);
  my(ar = ellanalyticrank(E));
  my(r = ar[1], Lstar = ar[2] / 2);
  my(bsd_base = ellbsd(E));

  my(res, pts = [], eff_used = 2);
  for(eff = 2, 4,
    eff_used = eff;
    res = ellrank(E, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );

  my(dt = getwalltime() - t0);
  if(#pts >= 2,
    pts = pts[1..2];
    pts = iferr(ellsaturation(E, pts, 50), err, pts);
    my(H = ellheightmatrix(E, pts));
    my(reg = matdet(H));
    my(sha_an = Lstar / (bsd_base * reg));
    my(h1 = ellheight(E, pts[1]), h2 = ellheight(E, pts[2]));
    printf("%-14s | %10d | 2/2 | %1d | %10.5f | %10.5f | %10.5f | %10.6f | %7d ms\n",
           label, N, eff_used, Lstar, reg, bsd_base * reg, sha_an, dt);
    printf("    P1 (h=%.3f) = %Ps\n", h1, pts[1]);
    printf("    P2 (h=%.3f) = %Ps\n", h2, pts[2]);
  ,
    printf("%-14s | %10d | %d/2 | %1d | %10.5f | %10s | %10s | %10s | %7d ms (bounds=[%d,%d])\n",
           label, N, #pts, eff_used, Lstar, "N/A", "N/A", "N/A", dt, res[1], res[2]);
    for(j = 1, #pts,
      printf("    P%d (h=%.3f) = %Ps\n", j, ellheight(E, pts[j]), pts[j]);
    );
  );
};

{
printf("%-14s | %10s | %3s | %1s | %10s | %10s | %10s | %10s | %10s\n",
       "Curve", "Conductor", "Pts", "e", "L''(1)/2!", "Regulator", "BSD_base*R", "Sha_an", "Time");
printf("%s\n", concat(vector(103, k, "-")));

/* 1) Non-CM 11a1 twist */
E11 = ellinit([0, -1, 1, -10, -20]);
E0 = ellinit(elltwist(E11, -1544));
Ed = ellchangecurve(E0, ellglobalred(E0)[2]);
resolve_r2("11a1[-1544]", Ed);

printf("%s\n", concat(vector(103, k, "-")));

/* 2) CM congruent-number curves (10 unresolved hits) */
r2_cong = [1858, 2273, 3017, 3433, 3593, 3778, 4481, 4793, 4843, 4889];
for(i = 1, #r2_cong,
  my(n = r2_cong[i]);
  my(Ec0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(Ec0, ellglobalred(Ec0)[2]));
  resolve_r2(Str("Cong[", n, "]"), En);
);
}
quit;
