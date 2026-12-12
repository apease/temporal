# Word-problem results on the sigma-rs branch fix/temporal-validation-bugs

The branch `fix/temporal-validation-bugs` of sigma-rs (based on 7fb9035, the
merge of PR 283) fixes several of the defects listed in `README.md`.  This
report compares it with an unmodified build of the same base commit on the
temporal word problems.

## How the comparison was run

Both builds ran `scripts/run_wordproblems.sh` with the same settings:

* `KBDIR=~/workspace/sumo` (current SUMO Merge.kif and its companion files)
* `VAMPIRE=~/Programs/vampire/vampire` (Vampire 5.0.1)
* `BACKENDS="subprocess portfolio"`, `LIMIT=60`, `JOBS=3`

The script also sets `SIGMA_PINNED_OWNERSHIP_DISABLE=1`.  The tests are the
100 word problems, each in its `full`, `core` and `assisted` form, on two
backends: 600 runs per build.  The embedded backend was not run, because it
still hangs on TFF problems (defect 6 below).

## Results

| kind     | backend    | baseline Theorem | fixed Theorem |
|----------|------------|-----------------:|--------------:|
| full     | subprocess | 1                | 1             |
| full     | portfolio  | 2                | 2             |
| core     | subprocess | 14               | 14            |
| core     | portfolio  | 14               | 14            |
| assisted | subprocess | 7                | 7             |
| assisted | portfolio  | 9                | 9             |

Every other run ended in `Timeout`.  No run of either build gave
`ContradictoryAxioms`, `Error` or `Hang`.

Only two of the 600 rows differ:

| test  | kind     | backend   | baseline        | fixed           |
|-------|----------|-----------|-----------------|-----------------|
| WP009 | assisted | portfolio | Timeout (61.6s) | Theorem (3.2s)  |
| WP058 | assisted | portfolio | Theorem (18.3s) | Timeout (61.7s) |

Neither difference comes from the branch.  Both tests were run twice more
on each build, two at a time:

| test  | baseline run 1 | baseline run 2 | fixed run 1 | fixed run 2 |
|-------|----------------|----------------|-------------|-------------|
| WP009 | Theorem 1.8s   | Theorem 1.8s   | Theorem 16.7s | Timeout 60.9s |
| WP058 | Theorem 16.6s  | Theorem 1.7s   | Theorem 1.7s  | Theorem 1.6s  |

Vampire's CASC portfolio divides the time limit among strategies, so these
two problems are solved or not depending on the machine's load.  With both
builds running at once, six provers were competing for the CPU.

**In short, the fixes do not change the outcome of any word problem at a
60-second limit.**

## What the fixes do change in the generated problems

The fixes do reach these problems.  For example, here is the TPTP each build
writes for two assisted tests (`sumo test -k`):

| problem           | build    | `$remainder_t` | `$remainder_f` | `$to_int($floor(..))` | `..1RePred` copies |
|-------------------|----------|---------------:|---------------:|----------------------:|-------------------:|
| WP002_assisted    | baseline | 14             | 0              | 0                     | 2                  |
| WP002_assisted    | fixed    | 0              | 14             | 6                     | 0                  |
| WP077_assisted    | baseline | 12             | 0              | 0                     | 2                  |
| WP077_assisted    | fixed    | 0              | 12             | 6                     | 0                  |

`README.md` says that WP002, WP054 and WP077 (assisted) were refuted by
their axioms alone (`ContradictoryAxioms`) because of `$remainder_t`.  That
did not happen in this run on the baseline either: those problems time out
on both builds.  Their selected axioms are now consistent with SUMO's
`RemainderFn`, but Vampire still finds no proof within 60 seconds.  The
same holds for WP007, WP014, WP052, WP062 and WP093 (defect 9): `FloorFn`
of a measure is now an integer term that reaches `dayOffset`'s integer
relation, but these problems still time out.

## Status of each defect

| README | defect | status on the branch |
|---|---|---|
| 4 | Top-level `forall` in a query became `exists` | **Fixed.** The re-ingested conjecture keeps its universal quantifier (`![X0: $i] : ...`), so a wrong conditional query is no longer "proved" by falsifying its antecedent. |
| 10 | `RemainderFn` translated to `$remainder_t` | **Fixed.** `$remainder_f`. The embedded backend, whose Vampire library has no `$remainder_f`, gets `a - b * $to_int($quotient($to_rat(a), $to_rat(b)))`. `(equal (RemainderFn -165 60) 15)` is now proved by the subprocess and the embedded backends; the baseline timed out on both. |
| 9 (first part) | `FloorFn` of a real typed `$real` | **Fixed.** `FloorFn`, `CeilingFn` and `RoundFn` of a real or rational are wrapped in `$to_int`, and their result sort is `Integer`, so `dayOffset` gets its `InPred` form. |
| 9 (second part) | `holdsDuring` silently dropped | **Fixed in part.** `sumo translate` warns that the formula needs `--lang thf`. A query with no first-order translation is now reported as an input error instead of running Vampire with no conjecture until the time limit. Dropped axioms are still not reported one by one. |
| 7 | LMDB reader slots leak when `sumo` is killed | **Fixed.** The readers of dead processes are cleared when the database is opened. |
| 5 | No guards on the disjunctive `beforeOrEqual` axiom | Already fixed upstream (49b51ed, "apply implicit type guards in TPTP audits"). |
| 8 | No domain guards for function arguments in FOF | Already fixed upstream (49b51ed). |
| 6 | Embedded Vampire loops in `TautologyDeletionISE` | **Not fixed.** The loop is in the Vampire library sigma-rs links (theo-kim/vampire-rs), and its interface has no way to interrupt a proof. It has to be fixed in that repository. |
| 1 | Embedded Vampire misses trivial arithmetic proofs, ignores the timeout | Not fixed (the timeout part is defect 6). |
| - | SInE leaves out clock rules without `SIGMA_PINNED_OWNERSHIP_DISABLE=1` | Not addressed. |

## Unit tests

The branch adds tests for each fix:

* `trans/formulas.rs`: the `$remainder_f` sign, `$to_int` of a real floor, no coercion of an integer ceiling.
* `prover/external/backends/vampire/lower.rs`: the `$remainder_f` expansion.
* `kb/prove.rs`: a universal query reaches the prover universally quantified; an untranslatable query is an input error.
* `persist/env.rs`: a killed process's reader slot is reclaimed.

`cargo test --release -p sigmakee-rs-core -p sigmakee` passes:

* 1782 core unit tests, plus the integration tests.
* The local toolchain, Rust 1.95, needs `RUSTC_BOOTSTRAP=1 RUSTFLAGS="-Zcrate-attr=feature(assert_matches)"` for existing tests that use `assert_matches`; CI's stable toolchain does not.
* `prover::saturate::model::extract::tests::tptp_cnf_end_to_end_yields_nonempty_program_with_horn_rules` fails whenever `$TPTP` is set to a directory without `Problems/PUZ/PUZ001-1.p`; it passes with `$TPTP` unset.
