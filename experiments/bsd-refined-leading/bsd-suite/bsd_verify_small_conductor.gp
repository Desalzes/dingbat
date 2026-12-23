\p 38

{
/* Small-conductor BSD verification suite (ranks 0..4 + nontrivial Sha) */
/* Format: [label, [a1, a2, a3, a4, a6], known_gens_list] */
curves = [
  ["11a1 (r=0, Sha=1)",      [0,-1,1,-10,-20],            []],
  ["37a1 (r=1, Sha=1)",      [0,0,1,-1,0],                [[0,0]]],
  ["389a1 (r=2, Sha=1)",     [0,1,1,-2,0],                [[-1,1],[0,0]]],
  ["5077a1 (r=3, Sha=1)",    [0,0,1,-7,6],                [[0,2],[1,0],[2,0]]],
  ["234446a1 (r=4, Sha=1)",  [1,-1,0,-79,289],            [[4,3],[5,-2],[6,-1],[7,3]]],
  ["571a1 (r=0, Sha=4)",     [0,-1,1,-929,-10595],        []],
  ["681b1 (r=0, Sha=9)",     [1,1,0,-1154,-15345],        []],
  ["1058d1 (r=0, Sha=25)",   [1,-1,0,-332311,-73733731],  []]
];

printf("%-26s | %10s | %2s | %12s | %12s | %10s\n", "Curve", "Conductor", "r", "L^(r)(1)/r!", "BSD_base*R", "Sha_an");
printf("%s\n", concat(vector(86, i, "-")));

for(i=1, #curves,
  label = curves[i][1];
  ainvs = curves[i][2];
  gens  = curves[i][3];
  E = ellinit(ainvs);
  N = ellglobalred(E)[1];
  ar = ellanalyticrank(E);
  r = ar[1];
  Lstar = ar[2] / r!;
  bsd_base = ellbsd(E);
  reg = if(#gens == 0, 1.0, matdet(ellheightmatrix(E, gens)));
  sha_an = Lstar / (bsd_base * reg);
  printf("%-26s | %10d | %2d | %12.6f | %12.6f | %10.6f\n", label, N, r, Lstar, bsd_base * reg, sha_an);
);
}
quit;
