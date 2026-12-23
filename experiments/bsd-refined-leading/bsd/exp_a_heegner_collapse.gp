\\ Experiment A: Direct Witness of Gross-Zagier / Heegner-Point Collapse at Rank 2
\\ Compares 37a1 (r=1, w_FE=-1, eps_N=+1) vs 389a1 (r=2, w_FE=+1, eps_N=-1)
\\ across admissible fundamental Heegner discriminants D < 0 with (D/N) = +1.
\\
\\ Fix vs v1: Atkin-Lehner involution on [A, B, C] (A = N*A') is
\\   W_N(tau) = -1/(N*tau) = (B + sqrt(D)) / (2*N*C),
\\ so Im(W_N(tau)) = sqrt(|D|) / (2*N*C) (swapping A' = A/N and C).

default(realprecision, 50);

\\ List all primitive reduced positive-definite binary quadratic forms of discriminant D < 0
reduced_forms(D) = {
  my(forms = List(), bmax, a, b, c, lim);
  bmax = sqrtint((-D) \ 3);
  for(b = 0, bmax,
    if((b - D) % 2 != 0, next);
    lim = (b^2 - D) \ 4;
    fordiv(lim, a,
      c = lim \ a;
      if(a < b || c < a, next);
      if(gcd(gcd(a, b), c) != 1, next);
      listput(forms, [a, b, c]);
      if(b > 0 && a > b && c > a,
        listput(forms, [a, -b, c]);
      );
    );
  );
  Vec(forms);
};

\\ Lift reduced form Q = [a, b, c] (disc D) to Heegner form [A, B, C] with N | A, B == beta (mod 2N)
heegner_form(Q, N, D, beta) = {
  my(a = Q[1], b = Q[2], c = Q[3], t, Mlat, U, v, p, r, bz, q, s, A, B, C, k);
  if(a % N == 0,
    if((b - beta) % (2*N) == 0,
      A = a; B = b; C = c;
    ,
      if(c % N == 0,
        a = a + b + c; b = b + 2*c;
      );
      if(a % N == 0,
        t = lift(Mod(-b, N) / Mod(c, N));
        Mlat = [1, 0; t, N];
        U = qflll(Mlat);
        v = Mlat * U[, 1];
        p = v[1]; r = v[2];
        bz = bezout(p, r);
        s = bz[1]; q = -bz[2];
        A = a*p^2 + b*p*r + c*r^2;
        B = 2*a*p*q + b*(p*s + q*r) + 2*c*r*s;
        C = a*q^2 + b*q*s + c*s^2;
      );
    );
  );
  if(a % N != 0,
    t = lift(Mod(-b - beta, N) / Mod(2*a, N));
    Mlat = [N, t; 0, 1];
    U = qflll(Mlat);
    v = Mlat * U[, 1];
    p = v[1]; r = v[2];
    bz = bezout(p, r);
    s = bz[1]; q = -bz[2];
    A = a*p^2 + b*p*r + c*r^2;
    B = 2*a*p*q + b*(p*s + q*r) + 2*c*r*s;
    C = a*q^2 + b*q*s + c*s^2;
  );
  k = -round(B / (2.0 * A));
  B = B + 2 * A * k;
  C = (B^2 - D) \ (4 * A);
  if(A <= 0 || A % N != 0 || (B - beta) % (2*N) != 0 || B^2 - 4*A*C != D,
    error("Heegner form assertion failed: ", [A, B, C], " for D=", D, " N=", N);
  );
  [A, B, C];
};

\\ Evaluate z(tau) = sum_{n=1}^M (a_n / n) * exp(2*pi*i*n*tau)
eval_mod_int(a_vec, tau) = {
  my(q = exp(2 * Pi * I * tau), qn = q, s = 0.0 + 0.0*I, M = #a_vec, n);
  for(n = 1, M,
    if(a_vec[n] != 0, s += (a_vec[n] / n) * qn);
    qn *= q;
  );
  s;
};

\\ Distance from z in C to period lattice Lambda_E = Z*w1 + Z*w2
lattice_dist(E, z) = {
  my(w1 = E.omega[1], w2 = E.omega[2], c2, c1, rem);
  c2 = round(imag(z) / imag(w2));
  rem = z - c2 * w2;
  c1 = round(real(rem) / real(w1));
  rem = rem - c1 * w1;
  [abs(rem), rem, c1, c2];
};

\\ Compute Heegner point sum z_K for (E, N, eps_N, D)
run_heegner_D(E, N, eps_N, D, is_rank1, P1) = {
  my(beta, forms, h, hforms, i, hf, tau, tau_w, im_best, min_im, M, a_vec,
     z_sum, z_i, max_zi, ld, dist, z_red, pt, uK, Ed, L_Ed, L1_Ed, L1_E, area,
     m, mP, found_m, h_yK, gz_ratio, Ap, C);

  beta = lift(sqrt(Mod(D, N)));
  if((beta - D) % 2 != 0, beta += N);
  if((beta^2 - D) % (4*N) != 0, error("beta failed for D=", D));

  forms = reduced_forms(D);
  h = #forms;
  hforms = vector(h, i, heegner_form(forms[i], N, D, beta));

  \\ Effective Im(tau) = max(sqrt(|D|)/(2*A), sqrt(|D|)/(2*N*C)) since A = N*A'
  min_im = 1e9;
  for(i = 1, h,
    hf = hforms[i];
    Ap = hf[1] \ N;
    C = hf[3];
    im_best = sqrt(-D) / (2.0 * N * min(Ap, C));
    if(im_best < min_im, min_im = im_best);
  );
  M = ceil(40 * log(10) / (2 * Pi * min_im)) + 25;
  a_vec = ellan(E, M);

  z_sum = 0.0 + 0.0*I;
  max_zi = 0.0;
  for(i = 1, h,
    hf = hforms[i];
    Ap = hf[1] \ N;
    C = hf[3];
    if(C < Ap,
      \\ W_N(tau) = (B + sqrt(D)) / (2*N*C), z(tau) = eps_N * z(W_N(tau))
      tau_w = (hf[2] + sqrt(D)) / (2.0 * N * C);
      z_i = eps_N * eval_mod_int(a_vec, tau_w);
    ,
      tau = (-hf[2] + sqrt(D)) / (2.0 * hf[1]);
      z_i = eval_mod_int(a_vec, tau);
    );
    if(abs(z_i) > max_zi, max_zi = abs(z_i));
    z_sum += z_i;
  );

  Ed = elltwist(E, D);
  ld = lattice_dist(E, z_sum);
  dist = ld[1];
  z_red = ld[2];
  uK = if(D == -3, 3, if(D == -4, 2, 1));

  if(is_rank1,
    L_Ed = lfun(Ed, 1);
    found_m = -1;
    if(dist < 1e-30,
      found_m = 0;
    ,
      pt = ellztopoint(E, z_red);
      for(m = 1, 12,
        mP = ellmul(E, P1, m);
        if(abs(pt[1] - mP[1]) < 1e-25,
          found_m = m;
          break;
        );
      );
    );
    L1_E = lfun(E, 1, 1);
    area = abs(imag(conj(E.omega[1]) * E.omega[2]));
    printf("  D=%-4d (h=%d, M=%5d) | L(E^D,1)=%11.7f | max|z_i|=%7.4f | dist=%.2e",
           D, h, M, L_Ed, max_zi, dist);
    if(found_m > 0,
      h_yK = found_m^2 * ellheight(E, P1);
      gz_ratio = (L1_E * L_Ed * uK^2 * sqrt(-D)) / (area * h_yK);
      printf(" | y_K=+/-%d*P1 | GZ_ratio=%.32g\n", found_m, gz_ratio);
    ,
      printf(" | y_K = O or unmatched (z_red=%.6g)\n", z_red);
    );
  ,
    L1_Ed = lfun(Ed, 1, 1);
    printf("  D=%-4d (h=%d, M=%5d) | L'(E^D,1)=%10.6f | max|z_i|=%7.4f | dist(z_K,Lam)=%.3e  ==> %s\n",
           D, h, M, L1_Ed, max_zi, dist, if(dist < 1e-30, "COLLAPSED TO O", "NON-ZERO!"));
  );
};

{
  printf("Experiment A (v2): Direct Witness of Gross-Zagier / Heegner-Point Collapse (37a1 vs 389a1)\n");
  printf("=======================================================================================================\n");
  t0 = getwalltime();

  E37 = ellinit([0, 0, 1, -1, 0]);
  printf("[Control] 37a1 (N=37, r=1, w_FE=-1 => eps_N=+1, P1=[0,0], deg(phi)=2):\n");
  printf("  GZ_ratio = L'(E,1)*L(E^D,1)*u_K^2*sqrt(|D|) / (Area(Lambda_E)*h_hat(y_K))\n");
  D_list_37 = [-7, -11, -40, -47, -67];
  for(i = 1, #D_list_37,
    run_heegner_D(E37, 37, 1, D_list_37[i], 1, [0, 0]);
  );
  printf("-------------------------------------------------------------------------------------------------------\n");

  E389 = ellinit([0, 1, 1, -2, 0]);
  printf("[Rank 2]  389a1 (N=389, r=2, w_FE=+1 => eps_N=-1; note w(E^D) = -1 so L(E^D,1) = 0):\n");
  D_list_389 = List();
  d_cur = -7;
  while(#D_list_389 < 6,
    if(isfundamental(d_cur) && kronecker(d_cur, 389) == 1,
      listput(D_list_389, d_cur);
    );
    d_cur -= 1;
  );
  for(i = 1, #D_list_389,
    run_heegner_D(E389, 389, -1, D_list_389[i], 0, 0);
  );

  dt = (getwalltime() - t0) / 1000.0;
  printf("=======================================================================================================\n");
  printf("Completed in %.3fs\n", dt);
  quit(0);
}
