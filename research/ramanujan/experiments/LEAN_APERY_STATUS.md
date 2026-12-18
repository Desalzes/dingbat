# Apéry recurrence formalization: milestone 1

Source for the recurrence and creative telescoping: Doron Zeilberger, [Creative Telescoping](https://sites.math.rutgers.edu/~zeilberg/mamarimY/ct1991.pdf), and [Apéry Number](https://mathworld.wolfram.com/AperyNumber.html).

## Scope
The new Lean file `CalcTheory/Ramanujan/Apery.lean` defines the binomial sum, states/proves its initial values by finite computation, and attempts to prove a uniqueness lemma for integer-valued sequences satisfying the recurrence. **The source was not compiled in this environment** (Lean/lake unavailable); its theorem status must be treated as *unverified* until `lake env lean CalcTheory/Ramanujan/Apery.lean` passes. In particular, no infinite-family recurrence theorem for the binomial sum has been proved.

## Next proof obligation
Construct and check a creative-telescoping certificate for
`F(n,k)=choose(n,k)^2 choose(n+k,k)^2`:

```
(n+1)^3 A(n+1) - (34n^3+51n^2+27n+5) A(n) + n^3 A(n-1) = 0.
```

The cited Zeilberger work supplies a telescoping expression. Translate the summand-level rational/polynomial identity into Lean, prove boundaries and the finite-sum telescoping step, then instantiate uniqueness.

## Verification command
```sh
lake env lean CalcTheory/Ramanujan/Apery.lean
```

Do not merge into master until compilation and mathematical review pass.
