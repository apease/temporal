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

## 4. A conjecture's top-level `forall` becomes `exists` (2.4.1)

```
sumo --kb TEMPORAL ask --backend subprocess --lang tff \
  "(forall (?T ?Y) (=> (and (instance ?T USThanksgivingDay) (during ?T ?Y) (instance ?Y (YearFn 2034))) (instance ?T (DayFn 22 (MonthFn November (YearFn 2034))))))"
```

answers **Proved**, although the date is wrong (it is November 23).  The TPTP
conjecture Sigma-rs writes is

```
tff(query_0, conjecture, ?[X1: $i] : ?[X0: $i] : ((s__instance(X0,s__USThanksgivingDay) & ...) => ...)).
```

`Conjecture::normalize` (`prover/mod.rs`) keeps the `forall`, but the external
backends' `intern_conjecture` (`prover/external/mod.rs`) re-ingests the
normalized conjecture as an inline source.  The sentence cache then runs it
through `expand_node` (`syntactic/caches/sentences.rs`), which strips a
top-level `forall` as it does for axioms, and `lower_conjecture` closes the
now-free variables existentially.  Any universally quantified conditional query
is then proved by choosing values that falsify its antecedent.  Both the
subprocess and the embedded backends are affected.  The `quantified_T1` and
`quantified_T2` tests of this repository are queries of this kind, so their
"Theorem" results do not show that the theory entails them.  The word problems
(`tests/wordproblems`) avoid top-level `forall` in their queries.

## 5. Domain guards missing from implications with a disjunctive antecedent (2.4.1)

Merge.kif states

```
(=> (or (before ?POINT1 ?POINT2) (equal ?POINT1 ?POINT2)) (beforeOrEqual ?POINT1 ?POINT2))
```

and declares `(domain beforeOrEqual 1 TimePoint)`.  Sigma-rs's guard
injection (`trans/rewrite/preprocess.rs`, `inject_domain_guards`) adds
`(instance ?V TimePoint)` guards to other implications, but this one reaches
TPTP unguarded, as `![X1,X0] : (X0 = X1 => s__beforeOrEqual(X0,X1))`.  As
`equal` is reflexive, every object is then `beforeOrEqual` itself, hence a
`TimePoint`, hence a `TimePosition`, hence a `ConstantQuantity`; and with
`(instance MilesPerHour FunctionQuantity)` and `(disjoint ConstantQuantity
FunctionQuantity)` the axioms are contradictory.  Every problem whose SInE
selection includes these few axioms gets `ContradictoryAxioms`.
`scripts/run_wordproblems.sh` loads a copy of Merge.kif with the guards
written out.

## 6. Embedded Vampire loops forever on TFF problems (2.4.1, source build at beaf651)

With the TEMPORAL knowledge base, `--backend embedded --lang tff` does not
return, even for `(subclass Walking Motion)` (with `--lang fof` it is proved
at once).  The `--timeout` is not enforced.  A backtrace of the busy thread:

```
#0 Inferences::TautologyDeletionISE::compare(Kernel::Literal*, Kernel::Literal*)
#1 Inferences::TautologyDeletionISE::sort(Kernel::Literal**, int)
#2 Inferences::TautologyDeletionISE::simplify(Kernel::Clause*)
#3 Inferences::CompositeISE::simplify(Kernel::Clause*)
#4 Saturation::SaturationAlgorithm::doImmediateSimplification(Kernel::Clause*)
...
#13 Api::prove(Kernel::Problem*)
#14 vampire_prove
#15 vampire_prover::ffi::Problem::unsynce_solve
```

`TautologyDeletionISE::sort` (vampire-sys/vampire-lib) is a quicksort whose
precondition is that `compare()` never returns 0 (no duplicate literals).  In a
release build the `case 0` branch is compiled out (`#if VDEBUG`), so when two
literals of a clause compare equal the partition loop never advances.
`compare()` looks only at the predicate number and the argument ids, so two
literals that differ in something else (or a clause the FFI lowering built with
a repeated literal that `DuplicateLiteralRemovalISE` did not catch) loop
forever.  The Vampire time limit is checked only between inference steps, so
it never fires.  In the word-problem runs the embedded backend proved only
problems whose selected axioms are pure integer arithmetic (15 of the 100
`core` tests, and the full problem WP026); on every problem that uses the
calendar axioms it had to be killed by the wall-clock limit of
`scripts/run_wordproblems.sh` (status `Hang`).

## 7. LMDB reader slots leak when `sumo` is killed (2.4.1)

A `sumo` process killed while it has the database open (here: by `timeout`,
because embedded Vampire ignored its time limit) keeps its LMDB reader slot.
After about 126 such kills every later `sumo` on that database fails at once:

```
ERROR failed to open DB: [db/error] LMDB error: MDB_READERS_FULL: Environment maxreaders limit reached
```

LMDB can reclaim the slots of dead processes (`mdb_reader_check`), but
Sigma-rs does not call it when it opens the environment.
`scripts/run_wordproblems.sh` gives each run its own copy of the database.

## 8. No domain guards for function arguments in FOF (2.4.1)

Merge.kif states

```
(=> (equal (SquareRootFn ?NUMBER1) ?NUMBER2) (equal (MultiplicationFn ?NUMBER2 ?NUMBER2) ?NUMBER1))
```

with `(domain SquareRootFn 1 RealNumber)`.  With `--lang fof` it reaches
TPTP with no guard, as
`![X0,X1,X2] : (s__SquareRootFn(X1) = X0 => s__MultiplicationFn(X0,X0) = X1)`,
so it applies to every object.  `ImaginaryPartFn` gives an `ImaginaryNumber`
for any argument, and with the range `RealNumber` of `MultiplicationFn` that
imaginary number is also real, which `(partition Number RealNumber
ImaginaryNumber ComplexNumber)` forbids.  `RemainderFn`'s axioms fail the same
way.  With `--lang tff` the sorts of the arithmetic functions keep this from
happening.  The guards are now written out in SUMO's Merge.kif, but any other
axiom that constrains a variable only through a function's domain is exposed
in the same way.

## 9. Real-valued measures cannot reach integer relations, and `holdsDuring` is dropped (2.4.1)

The number in `MeasureFn` is a `RealNumber`, and `FloorFn` is translated to
TPTP's `$floor`, whose value is `$real` although `FloorFn`'s range is
`Integer`.  `dayOffset` takes an `Integer` second argument, yet

```
sumo translate --lang tff '(=> (duration ?I (MeasureFn ?N DayDuration)) (dayOffset ?I (FloorFn ?N) ?I))'
```

gives

```
![X1: $real] : ![X0: $i] : (s__duration(X0,s__MeasureFn__1ReFn(X1,s__DayDuration))
  => s__dayOffset__1RePred(X0,$floor(X1),X0))
```

`s__dayOffset__1RePred` is a real-valued copy of the relation that no other
axiom uses; the theory's rules use `s__dayOffset__1InPred`.  Writing the
number as an `Integer` variable instead gives `MeasureFn__1ReFn($to_real(X),
...)`, which does not unify with a stated amount such as `95.0`.  So a duration
stated with SUMO's `(duration (WhenFn ?P) (MeasureFn ?N MinuteDuration))` cannot
be added to a clock time (`clockTimeAddition`) or a date (`dayOffset`).  The
word problems WP007, WP014, WP052, WP062 and WP093 fail for this reason.
Translating `FloorFn` (and `CeilingFn`, `RoundFn`) of a real to `$to_int`
would give an `$int` term with the declared range.

Separately, an axiom that uses `holdsDuring` (whose second argument is a
formula) is left out of FOF and TFF problems without a warning:

```
sumo translate --lang fof '(holdsDuring Today (age Ruth (MeasureFn 36 YearDuration)))'
```

prints nothing.  A query of that form is not posed at all.  This is the
expected treatment of a higher-order axiom, but a warning would help; the word
problems state a person's age on a day with the first-order `ageInYearsOn`.

## 10. `RemainderFn` is translated with the wrong sign (2.4.1)

Merge.kif documents `(RemainderFn ?NUMBER ?DIVISOR)` as having "the same sign
as ?DIVISOR", and relates it to `FloorFn`:

```
(=> (and (instance ?NUMBER1 Integer) (instance ?NUMBER2 Integer)
         (equal (RemainderFn ?NUMBER1 ?NUMBER2) ?NUMBER) (not (equal ?NUMBER2 0)))
    (equal (AdditionFn (MultiplicationFn (FloorFn (DivisionFn ?NUMBER1 ?NUMBER2)) ?NUMBER2) ?NUMBER) ?NUMBER1))
```

That is TPTP's `$remainder_f`.  Sigma-rs translates `RemainderFn` to
`$remainder_t` (`crates/core/src/trans/builtins.rs`), which takes the sign of
the dividend.  For -165 and 60, `$remainder_t` gives -45, and
floor(-165 / 60) x 60 - 45 = -225, not -165.  So any problem that has a
negative `RemainderFn` argument and selects this axiom is refuted by its
axioms alone.  In the word problems this happens to the assisted tests of
WP002, WP054 and WP077, whose clock arithmetic subtracts minutes
(`clockTimeAddition` with a negative amount): Vampire reports
`ContradictoryAxioms` from this axiom and one `clockTimeAddition` fact.
Replacing `$remainder_t` with `$remainder_f` in the generated problems removes
the contradiction.
