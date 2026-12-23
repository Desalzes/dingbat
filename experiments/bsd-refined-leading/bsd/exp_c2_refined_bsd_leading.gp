default(parisizemax, 4*1024*1024*1024);
default(realprecision, 38);

check_complex_bsd(label, coeffs, pts) = {
  my(E, gr, N, tam, tors, c_inf, omega_plus, Omega_E, ar, r, L_r, L_lead, H, reg, sha_an, ok, i);
  E = ellinit(coeffs);
  gr = ellglobalred(E);
  N = gr[1];
  tam = gr[3];
  tors = elltors(E)[1];
  c_inf = if(E.disc > 0, 2, 1);
  omega_plus = real(E.omega[1]);
  Omega_E = c_inf * omega_plus;
  ok = 1;
  for(i = 1, #pts, if(!ellisoncurve(E, pts[i]), ok = 0; printf("  [ERROR] Point %s not on %s!\n", pts[i], label)));
  if(!ok, return(0));
  ar = ellanalyticrank(E);
  r = ar[1];
  L_r = ar[2];
  L_lead = L_r / (r!);
  H = ellheightmatrix(E, pts);
  reg = matdet(H);
  sha_an = L_lead * tors^2 / (Omega_E * reg * tam);
  printf("\n[%s] coeffs=%s  N=%d  disc=%d  c_inf=%d\n", label, coeffs, N, E.disc, c_inf);
  printf("  r_an=%d  |tors|=%d  prod(c_v)=%d\n", r, tors, tam);
  printf("  Omega_E+=%.15f  Omega_E=%.15f\n", omega_plus, Omega_E);
  printf("  Reg_E=%.15f  L^(r)(E,1)/r!=%.15f\n", reg, L_lead);
  printf("  |Sha|_an=%.12f\n", sha_an);
  return([E, N, tam, tors, c_inf, r, reg, L_lead, sha_an]);
};

unit_root_ap(ap, p, prec) = {
  my(rts);
  rts = polrootspadic(x^2 - ap*x + p, p, prec);
  if(valuation(rts[1], p) == 0, return(rts[1]), return(rts[2]));
};

check_padic_reg(label, E, pts, p, prec) = {
  my(N, ap, alpha, e_fac, s2, Hvec, H, Rp, vRp, ve);
  N = ellglobalred(E)[1];
  ap = ellap(E, p);
  if(N % p == 0, printf("  p=%d: bad reduction (p|N)\n", p); return(0));
  if(ap % p == 0, printf("  p=%d: supersingular (a_p=%d)\n", p, ap); return(0));
  alpha = unit_root_ap(ap, p, prec + 4);
  e_fac = (1 - 1/alpha)^2;
  ve = valuation(e_fac, p);
  s2 = ellpadics2(E, p, prec);
  Hvec = ellpadicheightmatrix(E, p, prec, pts);
  H = Hvec[1] - s2 * Hvec[2];
  Rp = matdet(H);
  vRp = valuation(Rp, p);
  printf("  p=%d: a_p=%d  anomalous=%d  v_p(e_p)=%d  v_p(R_p)=%d  R_p=%s\n", p, ap, if((ap - 1) % p == 0, 1, 0), ve, vRp, Rp);
  return([ap, alpha, e_fac, Rp, vRp, ve]);
};

check_padic_bsd_full(label, E, pts, r, p, prec) = {
  my(t0, N, tam, tors, c_inf, ap, alpha, e_fac, s2, Hvec, H, Rp, vRp, M, xsym, Mp, mu, Lser, k, ck, logp, raw_ratio, log_ratio, bsd_rhs_const);
  t0 = gettime();
  N = ellglobalred(E)[1];
  tam = ellglobalred(E)[3];
  tors = elltors(E)[1];
  c_inf = if(E.disc > 0, 2, 1);
  ap = ellap(E, p);
  if(N % p == 0 || ap % p == 0, printf("  [SKIP] %s p=%d not good ordinary (a_p=%d)\n", label, p, ap); return(0));
  alpha = unit_root_ap(ap, p, prec + 6);
  e_fac = (1 - 1/alpha)^2;
  s2 = ellpadics2(E, p, prec + 2);
  Hvec = ellpadicheightmatrix(E, p, prec + 2, pts);
  H = Hvec[1] - s2 * Hvec[2];
  Rp = matdet(H);
  vRp = valuation(Rp, p);
  printf("\n--- p-adic BSD full check: %s at p=%d (prec=%d, N=%d, r=%d) ---\n", label, p, prec, N, r);
  printf("  a_p=%d  anomalous=%d  v_p(1-1/alpha)^2=%d  v_p(R_p)=%d\n", ap, if((ap - 1) % p == 0, 1, 0), valuation(e_fac, p), vRp);
  [M, xsym] = msfromell(E, 1);
  printf("  msfromell done (%d ms)\n", gettime());
  Mp = mspadicinit(M, p, prec);
  printf("  mspadicinit done (%d ms)\n", gettime());
  mu = mspadicmoments(Mp, xsym);
  Lser = mspadicseries(mu, 0);
  printf("  mspadicseries done (%d ms)\n", gettime());
  for(k = 0, r, ck = polcoef(Lser, k); printf("  c_%d: val=%s  val_str=%s\n", k, valuation(ck, p), ck));
  ck = polcoef(Lser, r);
  logp = log(1 + p + O(p^(prec + 4)));
  bsd_rhs_const = e_fac * Rp * tam / tors^2;
  raw_ratio = ck / bsd_rhs_const;
  log_ratio = (ck * logp^r) / bsd_rhs_const;
  printf("  expected c_inf*|Sha| (if |Sha|=1): %d\n", c_inf);
  printf("  raw_ratio = c_r / (e_p * R_p * tam / tors^2) = %s\n", raw_ratio);
  printf("  log_ratio = (c_r * log_p(1+p)^r) / (e_p * R_p * tam / tors^2) = %s\n", log_ratio);
};

{
  print("=================================================================");
  print("EXPERIMENT C2/C3: REFINED BSD LEADING COEFFICIENT AT RANK 2 & 3");
  print("=================================================================");

  print("\n### SECTION 0: CALIBRATION CONTROL (389a1, rank 2, p=5) ###");
  res389 = check_complex_bsd("389a1", [0, 1, 1, -2, 0], [[0, 0], [1, 0]]);
  check_padic_bsd_full("389a1", res389[1], [[0, 0], [1, 0]], 2, 5, 6);

  print("\n### SECTION 1: RANK-3 COMPLEX & P-ADIC BSD (5077a1, N=5077, r=3) ###");
  pts5077 = [[1, 0], [2, 0], [0, 2]];
  res5077 = check_complex_bsd("5077a1", [0, 0, 1, -7, 6], pts5077);
  E5077 = res5077[1];
  plist5077 = [5, 7, 11, 13, 17, 19];
  print("  Scanning p-adic regulator valuations on 5077a1:");
  for(i = 1, #plist5077, check_padic_reg("5077a1", E5077, pts5077, plist5077[i], 6));
  check_padic_bsd_full("5077a1", E5077, pts5077, 3, 5, 4);
  check_padic_bsd_full("5077a1", E5077, pts5077, 3, 7, 4);

  print("\n### SECTION 2: RANK-2 CASSELS 2-ISOGENY INVARIANCE (N=12544) ###");
  res_d56 = check_complex_bsd("12544.g1 (y^2=x^3-56x)", [0, 0, 0, -56, 0], [[8, 8], [9, 15]]);
  res_m14 = check_complex_bsd("12544.g2 (y^2=x^3+14x)", [0, 0, 0, 14, 0], [[1/4, 15/8], [2, 6]]);
  printf("\n  [ISOGENY INVARIANCE RATIOS: (y^2=x^3+14x) / (y^2=x^3-56x)]\n");
  printf("  L''(E,1)/2! ratio  = %.15f\n", res_m14[8] / res_d56[8]);
  printf("  Omega_E ratio      = %.15f\n", (if(res_m14[1].disc>0,2,1)*real(res_m14[1].omega[1])) / (if(res_d56[1].disc>0,2,1)*real(res_d56[1].omega[1])));
  printf("  Reg_E ratio        = %.15f\n", res_m14[7] / res_d56[7]);
  printf("  prod(c_v) ratio    = %.15f\n", res_m14[3] / res_d56[3]);
  printf("  |Sha|_an ratio     = %.15f\n", res_m14[9] / res_d56[9]);

  print("\n### SECTION 3: BANWAIT RANK-2 CM FAMILY (REGULATOR EXCESS & ANOMALOUS PRIMES) ###");
  res_d17 = check_complex_bsd("9248.c1 (y^2=x^3-17x)", [0, 0, 0, -17, 0], [[-1, 4], [-4, 2]]);
  check_padic_reg("9248.c1", res_d17[1], [[-1, 4], [-4, 2]], 5, 6);
  check_padic_reg("9248.c1", res_d17[1], [[-1, 4], [-4, 2]], 13, 6);

  res_m33 = check_complex_bsd("69696.i2 (y^2=x^3+33x)", [0, 0, 0, 33, 0], [[4, 14], [16, 68]]);
  check_padic_reg("69696.i2", res_m33[1], [[4, 14], [16, 68]], 5, 6);
  check_padic_reg("69696.i2", res_m33[1], [[4, 14], [16, 68]], 37, 6);

  res_m34 = check_complex_bsd("73984.d2 (y^2=x^3+34x)", [0, 0, 0, 34, 0], [[8, 28], [32, 184]]);
  check_padic_reg("73984.d2", res_m34[1], [[8, 28], [32, 184]], 5, 6);

  res_m39 = check_complex_bsd("48672.n2 (y^2=x^3+39x)", [0, 0, 0, 39, 0], [[3, 12], [27, 144]]);
  check_padic_reg("48672.n2", res_m39[1], [[3, 12], [27, 144]], 5, 8);
  check_padic_reg("48672.n2", res_m39[1], [[3, 12], [27, 144]], 13, 6);

  print("\nDONE.");
}
quit;
