\p 19

/* Compute BSD_base, BSD-predicted regulator R_BSD, and implied minimum
 * canonical height h(P2) under |Sha|=1 and |Sha|=4 for the 8 remaining
 * unresolved rank-2 congruent-number curves, then test ellrank at effort 5..6.
 */

{
cases = [
  [1858, [-1058, 49680]],
  [3017, [-567, 70560]],
  [3433, [1021772167374817/151735179024, 28097992659543027393745/59105707755576768]],
  [3593, [-2025, 133560]],
  [3778, [-578, 89760]],
  [4481, [-3969, 131040]],
  [4793, [-65790198016/50197225, 59359707234362352/355647339125]],
  [4889, [-15129/289, 173779320/4913]]
];

printf("=== Part 1: BSD-Predicted Regulators & Implied min h(P2) Bounds ===\n");
printf("%-10s | %10s | %9s | %9s | %10s | %7s | %9s | %9s\n",
       "Curve", "Conductor", "L''(1)/2!", "BSD_base", "R_BSD(1)", "h(P1)", "h2>=|S=1", "h2>=|S=4");
printf("%s\n", concat(vector(92, k, "-")));

curves = List();
for(i = 1, #cases,
  my(n = cases[i][1], P1 = cases[i][2]);
  my(Ec0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(Ec0, ellglobalred(Ec0)[2]));
  if(!ellisoncurve(En, P1), error("P1 not on minimal model for n=", n));

  my(N = ellglobalred(En)[1]);
  my(ar = ellanalyticrank(En));
  my(Lstar = ar[2] / 2);
  my(bsd_base = ellbsd(En));
  my(R1 = Lstar / bsd_base);
  my(h1 = ellheight(En, P1));
  my(h2_s1 = R1 / h1);
  my(h2_s4 = (R1 / 4) / h1);

  printf("Cong[%-4d] | %10d | %9.5f | %9.6f | %10.3f | %7.3f | %9.3f | %9.3f\n",
         n, N, Lstar, bsd_base, R1, h1, h2_s1, h2_s4);
  listput(curves, [n, En, N, Lstar, bsd_base]);
);

printf("\n=== Part 2: Higher ellrank Effort Test (effort 5 -> 6) ===\n");
printf("%-10s | %3s | %1s | %10s | %10s | %10s | %9s\n",
       "Curve", "Pts", "e", "Regulator", "BSD_base*R", "Sha_an", "Time");
printf("%s\n", concat(vector(74, k, "-")));

for(i = 1, #curves,
  my(n = curves[i][1], En = curves[i][2], Lstar = curves[i][4], bsd_base = curves[i][5]);
  my(t0 = getwalltime(), res, pts = [], eff_used = 5);
  for(eff = 5, 6,
    eff_used = eff;
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );
  my(dt = getwalltime() - t0);
  if(#pts >= 2,
    pts = pts[1..2];
    pts = iferr(ellsaturation(En, pts, 50), err, pts);
    my(reg = matdet(ellheightmatrix(En, pts)));
    my(sha_an = Lstar / (bsd_base * reg));
    printf("Cong[%-4d] | 2/2 | %1d | %10.4f | %10.5f | %10.6f | %6d ms\n",
           n, eff_used, reg, bsd_base * reg, sha_an, dt);
    printf("    P1 (h=%.3f) = %Ps\n", ellheight(En, pts[1]), pts[1]);
    printf("    P2 (h=%.3f) = %Ps\n", ellheight(En, pts[2]), pts[2]);
  ,
    printf("Cong[%-4d] | %d/2 | %1d | %10s | %10s | %10s | %6d ms (bounds=[%d,%d])\n",
           n, #pts, eff_used, "N/A", "N/A", "N/A", dt, res[1], res[2]);
  );
);
}
quit;
