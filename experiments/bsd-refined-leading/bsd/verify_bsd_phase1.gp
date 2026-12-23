\\ Phase 1 BSD Full Leading-Term Verification Harness (PARI/GP, 55-digit precision)
\\ Verifies:
\\   L^(r)(E, 1) / r!  ==  (Omega_E * R_E * |Sha(E/Q)| * prod_p c_p) / |E(Q)_tors|^2
\\ across 11a1 (r=0, Sha=1), 37a1 (r=1, Sha=1), 389a1 (r=2, Sha=1),
\\ 5077a1 (r=3, Sha=1), 571a1 (r=0, Sha=4), 681b1 (r=0, Sha=9).

default(realprecision, 55);

\\ Explicit functional-equation sum for k=0 (G_0 = exp(-x)) and k=1 (G_1 = E_1(x))
L_explicit_sum(E, N, k, target_dps) = {
  my(M, a, c, s, n, x, g);
  M = ceil((target_dps + 8) * log(10) / (2 * Pi) * sqrt(N)) + 20;
  a = ellan(E, M);
  c = 2 * Pi / sqrt(N);
  s = 0.0;
  for(n = 1, M,
    if(a[n] != 0,
      x = c * n;
      g = if(k == 0, exp(-x), eint1(x));
      s += (a[n] / n) * g;
    );
  );
  [2 * s, M];
};

verify_curve(label, coeffs, expected_N, r, expected_sha, gens) = {
  my(E, gr, N, prod_cp, bad_primes, tors, tors_ord, c_inf, omega, reg, hmat,
     L_val, L_dir, M_terms, rhs_unit, sha_an, err, digits, ok, i, P, k, vk, vdir);

  E = ellinit(coeffs);
  for(i = 1, #gens,
    P = gens[i];
    if(!ellisoncurve(E, P), error("Generator not on curve: ", label, " ", P));
  );

  gr = ellglobalred(E);
  N = gr[1];
  if(N != expected_N, error("Conductor mismatch for ", label, ": got ", N));
  prod_cp = gr[3];
  bad_primes = gr[4][,1]~;

  tors = elltors(E);
  tors_ord = tors[1];

  c_inf = if(E.disc > 0, 2, 1);
  omega = c_inf * E.omega[1];

  if(#gens == 0,
    reg = 1.0;
  ,
    hmat = ellheightmatrix(E, gens);
    reg = matdet(hmat);
  );

  printf("Curve %-6s | N=%-4d | r=%d | disc=%d\n", label, N, r, E.disc);
  printf("  Bad primes  : %s  => prod c_p = %d\n", Str(bad_primes), prod_cp);
  printf("  Torsion     : |E(Q)_tors| = %d (structure %s)\n", tors_ord, Str(tors[2]));
  printf("  Real period : Omega_E = %.38g (c_inf=%d)\n", omega, c_inf);
  printf("  Regulator   : R_E     = %.38g\n", reg);

  \\ Verify lower same-parity derivatives vanish numerically (explicit functional-eq sum)
  forstep(k = r % 2, r - 2, 2,
    vdir = L_explicit_sum(E, N, k, 40);
    vk = vdir[1];
    printf("  Zero check  : |L^(%d)(1)/%d!| = %.4e (explicit %d-term sum)\n", k, k, abs(vk), vdir[2]);
    if(abs(vk) > 1e-35, error("Lower derivative did not vanish for ", label));
  );

  \\ Compute L^(r)(E, 1)/r! via PARI lfun (Dokchitser/Cohen-Molin)
  L_val = lfun(E, 1, r) / r!;

  \\ Independent cross-check via explicit G_0/G_1 functional-equation sum for r <= 1
  if(r <= 1,
    vdir = L_explicit_sum(E, N, r, 45);
    L_dir = vdir[1];
    M_terms = vdir[2];
    printf("  L^(r)(1)/r! : %.38g (lfun)\n", L_val);
    printf("  Explicit sum: %.38g (%d terms, |diff|=%.2e)\n", L_dir, M_terms, abs(L_val - L_dir));
  ,
    printf("  L^(r)(1)/r! : %.38g (lfun)\n", L_val);
  );

  rhs_unit = (omega * reg * prod_cp) / (tors_ord^2);
  sha_an = L_val / rhs_unit;
  err = abs(sha_an - expected_sha);
  digits = if(err > 0, -log(err) / log(10), 55.0);
  ok = (digits >= 30.0);

  printf("  Inferred Sha: %.42g (expected %d)\n", sha_an, expected_sha);
  printf("  Agreement   : %.1f decimal digits | %s\n", digits, if(ok, "PASS", "FAIL"));
  printf("------------------------------------------------------------------------------------------\n");
  ok;
};

{
  printf("BSD Full Leading-Term Verification via PARI/GP (working precision: %d digits)\n", default(realprecision));
  printf("==========================================================================================\n");
  t0 = getwalltime();
  ok_all = 1;
  ok_all = ok_all && verify_curve("11a1",   [0, -1, 1, -10, -20],    11,   0, 1, []);
  ok_all = ok_all && verify_curve("37a1",   [0, 0, 1, -1, 0],        37,   1, 1, [[0, 0]]);
  ok_all = ok_all && verify_curve("389a1",  [0, 1, 1, -2, 0],        389,  2, 1, [[-1, 1], [0, 0]]);
  ok_all = ok_all && verify_curve("5077a1", [0, 0, 1, -7, 6],        5077, 3, 1, [[1, 0], [2, 0], [0, 2]]);
  ok_all = ok_all && verify_curve("571a1",  [0, -1, 1, -929, -10595], 571, 0, 4, []);
  ok_all = ok_all && verify_curve("681b1",  [1, 1, 0, -1154, -15345], 681, 0, 9, []);
  dt = (getwalltime() - t0) / 1000.0;
  printf("OVERALL: %s (elapsed: %.3fs)\n", if(ok_all, "ALL 6 BENCHMARKS PASSED (>= 30 digits)", "FAILED"), dt);
  quit(if(ok_all, 0, 1));
}
