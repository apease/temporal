# Sigma-rs defects found while validating this theory

## 1. Embedded Vampire ignores the timeout and misses trivial arithmetic proofs (2.3.0 – 2.4.1)

`embedded-arithmetic.kif` defines four small integer rules.  Load it as a KB
(on its own; Merge.kif is not needed) and ask:

```
sumo --kb B5 ask --backend embedded   --lang tff --timeout 10 "(rrem 8 1)"
sumo --kb B5 ask --backend subprocess --lang tff --timeout 10 "(rrem 8 1)"
```

| query          | `--backend subprocess` (Vampire 5.0.1) | `--backend embedded` |
|----------------|----------------------------------------|----------------------|
| `(rge 5 1)`    | Proved                                 | no answer            |
| `(rrem 8 1)`   | Proved                                 | still running after 60 s with `--timeout 10` |
| `(radd 3 4)`   | Proved with `scripts/vampire-temporal`  | still running after 60 s with `--timeout 10` |
| `(rchain 3 4)` | Proved with `scripts/vampire-temporal`  | still running after 60 s with `--timeout 10` |

Each query needs one rule instance and the evaluation of a ground integer
comparison, remainder or sum.  The embedded prover does not find these proofs
and does not stop at the time limit.  For this reason every result in this repository was
produced with `--backend subprocess`.

## 2. Integer sums typed as `$real` (2.1.0)

The `sumo` 2.1.0 binary in `~/.sigmakee/bin` translates an `AdditionFn` of two
`Integer` terms to a `$real` term in TFF.  So every rule that passes a
sum to an `Integer` argument is ill-sorted, and Vampire rejects the problem.
Version 2.4.1 keeps `int + int` as `$int`.  Run `sumo update` before you use this theory.

## 3. Note on `--mode vampire`

The subprocess backend runs Vampire with `--mode vampire`, a single default
strategy that cannot unify through arithmetic (for example `(radd 3 4)` against
`(radd ?X (FloorFn (AdditionFn ?X 1)))`).  `scripts/vampire-temporal` keeps
every argument Sigma-rs passes and replaces only the strategy.  This is not
a defect, but most arithmetic theories need it.
