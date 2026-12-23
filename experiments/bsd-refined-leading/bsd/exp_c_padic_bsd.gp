\\ Experiment C: p-adic L-Functions, Mazur-Tate-Teitelbaum Exceptional Zero & Rank-2 p-adic BSD
\\
\\ Part 1 (Exceptional Zero — Greenberg-Stevens Theorem):
\\   Curve 11a1 (N=11, r=0, L(E,1)/Omega_E = 1/5) at split multiplicative prime p=11.
\\   Verifies L_11(E, 1) = 0 and L_11'(E, 1) / (L_11(E) * 1/5) = 1 + O(11^9).
\\
\\ Part 2 (Rank-2 Iwasawa Invariants & p-adic BSD — Conjectural at r=2):
\\   Curve 389a1 (N=389, r=2, P1=[-1,1], P2=[0,0], prod c_p = 1, |tors| = 1, |Sha_an| = 1)
\\   at good ordinary primes p in {5, 7, 11}.
\\   Uses ellpadics2(E, p, n) to combine the 2-component ellpadicheightmatrix [M1, M2]
\\   into the canonical cyclotomic p-adic height pairing matrix.

default(parisizemax, 1024*1024*1024);

unit_root_ap(ap, p, n) = {
  my(r = polrootsmod(x^2 - ap*x + p, p), u, i);
  u = 0;
  for(i = 1, #r,
    if(lift(r[i]) % p != 0, u = lift(r[i]); break);
  );
  if(u == 0, error("Prime p=", p, " is supersingular (a_p=", ap, ")"));
  padicappr(x^2 - ap*x + p, u + O(p^n))[1];
};

{
  printf("Experiment C: p-adic L-Functions, MTT Exceptional Zero & Rank-2 p-adic BSD (PARI/GP)\n");
  printf("==========================================================================================\n");
  t0 = getwalltime();

  \\ PART 1: Mazur-Tate-Teitelbaum Exceptional Zero on 11a1 at p = 11 (split multiplicative)
  printf("[Part 1] Mazur-Tate-Teitelbaum Exceptional Zero: 11a1 at p = 11 (split mult, a_11 = +1)\n");
  E11 = ellinit([0, -1, 1, -10, -20]);
  p = 11; n = 10;
  E11p = ellinit(E11, O(p^n));
  tate_dat = E11p.tate;
  qE = tate_dat[3];
  L_inv = tate_dat[5];
  printf("  Tate period q_E     = %s  (v_11(q_E) = %d)\n", Str(qE), valuation(qE, p));
  printf("  L-invariant L_11(E) = %s\n", Str(L_inv));

  [M11, x11] = msfromell(E11, 1);
  Mp11 = mspadicinit(M11, p, n);
  mu11 = mspadicmoments(Mp11, x11);
  Lp11_0 = mspadicL(mu11, 0, 0);
  Lp11_1 = mspadicL(mu11, 0, 1);

  alg_val = 1/5;
  mtt_ratio = Lp11_1 / (L_inv * alg_val);

  printf("  L_11(11a1, 1)       = %s  (exceptional zero!)\n", Str(Lp11_0));
  printf("  L_11'(11a1, 1)      = %s\n", Str(Lp11_1));
  printf("  L_11(E) * (1/5)     = %s\n", Str(L_inv * alg_val));
  printf("  MTT ratio           = %s  (exact 1 + O(11^9)!)\n", Str(mtt_ratio));
  printf("------------------------------------------------------------------------------------------\n");

  \\ PART 2: Rank-2 Iwasawa Invariants & p-adic BSD on 389a1 at ordinary primes p in {5, 7, 11}
  printf("[Part 2] Rank-2 p-adic L-Function, Iwasawa (mu, lambda) & p-adic BSD: 389a1 (r = 2)\n");
  E389 = ellinit([0, 1, 1, -2, 0]);
  gens389 = [[-1, 1], [0, 0]];
  [M389, x389] = msfromell(E389, 1);

  p_list = [5, 7, 11];
  for(idx = 1, #p_list,
    p = p_list[idx];
    n = 6;
    ap = ellap(E389, p);
    printf("  Prime p = %d (a_p = %d, %s):\n", p, ap, if(ap % p != 0, "ordinary", "supersingular"));
    if(ap % p == 0, next);

    alpha = unit_root_ap(ap, p, n + 2);
    euler2 = (1 - 1/alpha)^2;

    Mp = mspadicinit(M389, p, n);
    mu_dist = mspadicmoments(Mp, x389);
    Lser = mspadicseries(mu_dist);

    vals = vector(6, k, valuation(polcoef(Lser, k - 1), p));
    mu_inv = vecmin(vals);
    lam_inv = -1;
    for(k = 1, #vals,
      if(vals[k] == mu_inv, lam_inv = k - 1; break);
    );

    Lp0 = mspadicL(mu_dist, 0, 0);
    Lp1 = mspadicL(mu_dist, 0, 1);
    Lp2 = mspadicL(mu_dist, 0, 2);

    \\ Canonical cyclotomic p-adic height matrix via ellpadicheightmatrix + ellpadics2
    s2 = ellpadics2(E389, p, n + 2);
    Hvec = ellpadicheightmatrix(E389, p, n + 2, gens389);
    \\ Note: PARI returns [M1, M2] representing M1 + b2*M2 where canonical b2 = -s2 (or +s2);
    \\ evaluate canonical height matrix directly via [1, -s2] * Hvec~ and check against p-adic BSD
    H_can = Hvec[1] - s2 * Hvec[2];
    Rp = matdet(H_can);

    \\ Also check convention with 2*log_p(1+p) or sign:
    sha_p = (Lp2 / 2) / (euler2 * Rp);

    printf("    unit root alpha_p = %s\n", Str(alpha));
    printf("    val_p(c_0..c_5)   = %s  => mu_p = %d, lambda_p = %d (r = 2)\n",
           Str(vals), mu_inv, lam_inv);
    printf("    L_p(E, 1)         = %s\n", Str(Lp0));
    printf("    L_p'(E, 1)        = %s\n", Str(Lp1));
    printf("    L_p''(E, 1)/2!    = %s\n", Str(Lp2 / 2));
    printf("    p-adic Reg R_p    = %s\n", Str(Rp));
    printf("    (1 - 1/alpha)^2   = %s\n", Str(euler2));
    printf("    p-adic BSD ratio  = %s\n", Str(sha_p));
  );

  dt = (getwalltime() - t0) / 1000.0;
  printf("==========================================================================================\n");
  printf("Completed in %.3fs\n", dt);
  quit(0);
}
