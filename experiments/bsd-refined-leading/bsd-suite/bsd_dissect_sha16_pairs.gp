\p 19

/* Dissect Tamagawa numbers, real periods, regulators, L-values, and 2-Selmer
 * ranks for the (n, 2n) |Sha|-jump pairs:
 *   1) (34241, 68482)
 *   2) (49601, 99202)
 *   3) (93193, 186386)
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

dissect_curve(n) =
{
  my(t0 = getwalltime());
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(gred = ellglobalred(E0));
  my(En = ellchangecurve(E0, gred[2]));
  my(N = gred[1]);
  my(c_prod = gred[3]);

  /* Local Tamagawa numbers & Kodaira types at all bad primes p | 2n */
  my(badp = factor(2 * n)[, 1]);
  my(tam_str = "", c2 = 1);
  for(i = 1, #badp,
    my(p = badp[i]);
    my(lr = elllocalred(En, p));
    my(cp = lr[4], kod = lr[2]);
    if(p == 2, c2 = cp);
    if(i > 1, tam_str = Str(tam_str, ", "));
    tam_str = Str(tam_str, "c_", p, "=", cp, "(kod=", kod, ")");
  );

  my(omega1 = En.omega[1]);
  my(tors = elltors(En)[1]);
  my(bsd = ellbsd(En));
  my(bsd_check = (2 * omega1 * c_prod) / tors^2);

  my(ar = ellanalyticrank(En));
  my(r = ar[1], Lstar = ar[2] / r!);

  my(res, pts = [], eff_used = 0);
  for(eff = 0, 4,
    eff_used = eff;
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= r, break);
  );

  my(rmin = res[1], rmax = res[2], s = res[3], s2 = rmax + s);
  my(reg = -1.0, sha_an = -1.0, hvec = []);
  if(#pts >= r && r > 0,
    pts = iferr(ellsaturation(En, pts[1..r], 50), err, pts[1..r]);
    reg = matdet(ellheightmatrix(En, pts));
    sha_an = Lstar / (bsd * reg);
    hvec = vector(r, j, ellheight(En, pts[j]));
  );
  if(r == 0,
    reg = 1.0;
    sha_an = Lstar / bsd;
  );

  my(dt = getwalltime() - t0);
  printf("Cong[%d] (%d mod 8) | fac = %s | time = %d ms\n", n, n % 8, fmt_fac(n), dt);
  printf("  Conductor N  = %d\n", N);
  printf("  Tamagawa     = prod=%d | %s\n", c_prod, tam_str);
  printf("  Real period  = Omega1=%.10f | 2*Omega1=%.10f | |E_tors|=%d\n", omega1, 2 * omega1, tors);
  printf("  ellbsd(E)    = %.10f (check 2*Omega1*prod(c_p)/|T|^2 = %.10f)\n", bsd, bsd_check);
  printf("  2-Selmer     = bounds=[%d,%d], s=%d, s_2=(b2+s)=%d (eff=%d)\n", rmin, rmax, s, s2, eff_used);
  printf("  Analytic     = rank=%d | L^(%d)(1)/%d! = %.10f\n", r, r, r, Lstar);
  if(reg > 0,
    printf("  Mordell-Weil = RESOLVED %d/%d | R=%.8f | Sha_an=%.10f (round=%d, err=%.2e)\n",
           r, r, reg, sha_an, round(sha_an), abs(sha_an - round(sha_an)));
    for(j = 1, #hvec,
      printf("    P%d (h=%.4f) = %Ps\n", j, hvec[j], pts[j]);
    );
  ,
    printf("  Mordell-Weil = UNRESOLVED %d/%d | L*/ellbsd = %.6f\n", #pts, r, Lstar / bsd);
  );
  [n, N, c2, c_prod, omega1, bsd, r, Lstar, reg, sha_an, rmax, s, s2];
};

{
pairs = [[34241, 68482], [49601, 99202], [93193, 186386]];

for(idx = 1, #pairs,
  my(n1 = pairs[idx][1], n2 = pairs[idx][2]);
  printf("========================================================================\n");
  printf("PAIR %d: Cong[%d]  vs  Cong[%d] (= 2 * %d)\n", idx, n1, n2, n1);
  printf("========================================================================\n");
  my(a = dissect_curve(n1));
  printf("------------------------------------------------------------------------\n");
  my(b = dissect_curve(n2));
  printf("--- Ratio Comparison (2n / n) ---\n");
  printf("  N(2n) / N(n)           = %.6f\n", b[2] / a[2]);
  printf("  c_2(2n) / c_2(n)       = %d / %d = %.6f\n", b[3], a[3], b[3] / a[3]);
  printf("  prod_cp(2n)/prod_cp(n) = %d / %d = %.6f\n", b[4], a[4], b[4] / a[4]);
  printf("  Omega1(2n) / Omega1(n) = %.10f (1/sqrt(2) = %.10f)\n", b[5] / a[5], 1 / sqrt(2));
  printf("  ellbsd(2n) / ellbsd(n) = %.10f\n", b[6] / a[6]);
  printf("  L*(2n) / L*(n)         = %.10f (ranks: %d -> %d)\n", b[8] / a[8], a[7], b[7]);
  if(a[9] > 0 && b[9] > 0,
    printf("  R(2n) / R(n)           = %.10f\n", b[9] / a[9]);
    printf("  Sha(2n) / Sha(n)       = %.10f (%.1f -> %.1f)\n", b[10] / a[10], a[10], b[10]);
  );
  printf("  2-Selmer (b2, s, s_2)  = (%d, %d, %d) -> (%d, %d, %d)\n\n",
         a[11], a[12], a[13], b[11], b[12], b[13]);
);
}
quit;
