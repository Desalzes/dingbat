\p 28

/* Resolve the two unresolved r=1, s_2=5 (b2=1, s=4) curves from the
 * {1, 1, 3} mod 8 scan in (250000, 1000000]:
 *   n = 633859 -> 2n = 1267718  (19 * 73 * 457)
 *   n = 722091 -> 2n = 1444182  (3 * 313 * 769)
 *
 * Skips ellheegner completely and runs ellrank(E_2n, 4) then ellrank(E_2n, 5),
 * followed by ellsaturation(B=200) to determine the generator height and exact |Sha|.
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

resolve_one(n) =
{
  my(d = 2 * n);
  printf("\n====================================================================\n");
  printf("Target: Cong[%d] -> [%d] | %s\n", n, d, fmt_fac(n));
  printf("====================================================================\n");

  my(t0 = getwalltime());
  my(E0 = ellinit([0, 0, 0, -d^2, 0]));
  my(g0 = ellglobalred(E0));
  my(E2 = ellchangecurve(E0, g0[2]));
  my(N = g0[1], cprod = g0[3]);
  my(bsd = ellbsd(E2));
  my(ar = ellanalyticrank(E2));
  my(r = ar[1], Lstar = ar[2] / r!);
  my(prod_R_Sha = Lstar / bsd);
  printf("Conductor N = %d | cprod = %d | r_an = %d\n", N, cprod, r);
  printf("L*(E_2n, 1) = %.10f | bsd = %.10e | R * |Sha| = %.10f (%d ms)\n",
         Lstar, bsd, prod_R_Sha, getwalltime() - t0);
  printf("Implied h(P) if |Sha|=16: %.6f | if |Sha|=64: %.6f | if |Sha|=144: %.6f\n",
         prod_R_Sha / 16, prod_R_Sha / 64, prod_R_Sha / 144);

  my(pt = [], src = "none");

  for(eff = 4, 5,
    my(te = getwalltime());
    printf("  Running ellrank(E_2n, %d)...\n", eff);
    my(res = iferr(ellrank(E2, eff), err, printf("  ellrank(eff=%d) error: %s\n", eff, err); []));
    if(#res >= 4,
      printf("  ellrank(eff=%d): rmin=%d rmax=%d s=%d pts=%d (%d ms)\n",
             eff, res[1], res[2], res[3], #res[4], getwalltime() - te);
      if(#res[4] >= 1,
        pt = res[4][1];
        src = Str("ellrank(eff=", eff, ")");
        break;
      );
    );
  );

  if(#pt == 0,
    printf("  RESULT: STILL UNRESOLVED after ellrank(eff=4, 5)\n");
    return(0);
  );

  my(h_raw = ellheight(E2, pt));
  my(sha_raw = prod_R_Sha / h_raw);
  printf("  Raw point (%s): oncurve=%d | h_raw = %.10f | (R*|Sha|)/h_raw = %.10f\n",
         src, ellisoncurve(E2, pt), h_raw, sha_raw);

  my(ts = getwalltime());
  my(psat_v = iferr(ellsaturation(E2, [pt], 200), err,
                    printf("  ellsaturation error: %s\n", err); [pt]));
  my(psat = psat_v[1]);
  my(h_sat = ellheight(E2, psat));
  my(sha_sat = prod_R_Sha / h_sat);
  my(idx = round(sqrt(h_raw / h_sat)));
  my(k = round(sqrt(max(0.0, sha_sat))));
  my(sha_int = if(abs(sha_sat - k^2) < 1e-4, k^2, -1));

  printf("  Saturated (B=200, %d ms): index=%d | h_sat = %.10f | |Sha|_an = %.10f | |Sha|_int = %d\n",
         getwalltime() - ts, idx, h_sat, sha_sat, sha_int);
  printf("  Generator x-digits: num=%d den=%d | y-digits: num=%d den=%d\n",
         #Str(numerator(psat[1])), #Str(denominator(psat[1])),
         #Str(numerator(psat[2])), #Str(denominator(psat[2])));
  if(#Str(psat) <= 240,
    printf("  Generator P = %s\n", Str(psat));
  );
  return(1);
};

{
targets = [633859, 722091];
for(i = 1, #targets, resolve_one(targets[i]));
}
quit;
