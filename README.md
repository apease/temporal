# Gregorian calendar arithmetic in SUMO

This repository is a SUO-KIF/SUMO version of the TFF0 calendar theory by P. Stanica,
[pstanica/temporal_vampire](https://github.com/pstanica/temporal_vampire), commit
`e80db3b`.  This is from the paper 

Pease, A., and Stanica, P. (2026). Bridging the gap: A complete axiomatization of Gregorian date arithmetic and scheduling logic for automated theorem provers. In Proceedings of the FLoC26 workshop on Practical Aspects of Automated Reasoning (PAAR).  
https://adampease.org/assets/papers/CalendarLogic.pdf

The conversion has these properties:

* Dates and times are written as SUMO time terms: `(DayFn ?D (MonthFn ?MONTH (YearFn ?Y)))`,
  `(MinuteFn ?MI (HourFn ?H ...))`, and the SUMO month classes `January` … `December`
  and weekday classes `Monday` … `Sunday`.  No relation takes separate year, month
  and day arguments in place of a date.
* The theory uses SUMO's own vocabulary wherever SUMO already has it: `earlier` and `meetsTemporally` for the order of
  days, `LeapYear` for leap years, `subclass` of a weekday class for "this day
  is a Friday", `Day`, `Month`, `Year` and `PositiveInteger`.
* The four files load with `Merge.kif` and `Mid-level-ontology.kif`.  Sigma-rs's
  validator reports no error in them.

| File | Contents | Original |
|---|---|---|
| `temporal-structural.kif` | month numbers, month and year lengths, leap years, valid dates, Zeller's congruence, `dayOfWeek` | `T1_structural.tff` |
| `temporal-core.kif` | day-index normalization (`gregorianDayIndexDate`), clock and date-time addition, nth/last weekday of a month, leap-day counts, year spans, bridges to `earlier` / `meetsTemporally` | `T2_core_no_accel.tff` |
| `temporal-accelerators.kif` | 1/4/10/100/400-year jumps, month and 400-year weekday hoppers | the 7 accelerators of `T2_full_sound.tff` |
| `temporal-anchors.kif` | the 66 closed anchors (weekdays, February lengths, year spans) | rest of `T3_validated_anchors.tff` |
| `tests/ground/*.kif.tq` | the 200 conjectures of `ground_200_corrected.tff` | |
| `tests/quantified_T1/*.kif.tq`, `tests/quantified_T2/*.kif.tq` | the 6 + 6 quantified queries | `quantified_T1.tff`, `quantified_T2.tff` |

## Vocabulary mapping

| TFF (original) | SUMO / this theory |
|---|---|
| `ymd(Y,M,D)` | `(DayFn D (MonthFn <Month> (YearFn Y)))` |
| `dt(Y,M,D,H,MI)` | `(MinuteFn MI (HourFn H (DayFn …)))` |
| weekday constants `mon` … `sun` | SUMO classes `Monday` … `Sunday` |
| `weekday(Date, W)` | `(dayOfWeek Day Weekday)`, linked to `(subclass Day Weekday)` |
| `is_leap_year(Y)` | `(instance Y GregorianLeapYearNumber)`, linked to `(instance (YearFn Y) LeapYear)` |
| `valid_day(D)` | `(instance D DayOfMonthNumber)` |
| `is_days_in_month`, `is_days_in_year` | `daysInGregorianMonth`, `daysInGregorianYear` |
| `valid_date` | `validGregorianDate` |
| `zeller`, `map_iso`, `map_name_to_int` | `zellerCongruence`, `zellerWeekdayCode`, `weekdayZellerCode` |
| `calc_date(I, M, Y, ymd(…))` | `(gregorianDayIndexDate I M Y Day)` |
| `normalize_time(SH,SM,AH,AM,EH,EM,DD)` | `(clockTimeAddition (MinuteFn SM (HourFn SH Day)) AH AM (MinuteFn EM (HourFn EH Day)) DD)` |
| `calc_datetime(Y,M,D,H,MI,AD,AH,AM,R)` | `(dateTimeAddition Start AD AH AM R)` |
| `nth_weekday_date`, `last_weekday_date` | `(nthWeekdayOfMonth N Weekday Month Day)`, `(lastWeekdayOfMonth Weekday Month Day)` |
| `calc_nth_offset` | `weekdayOffset` |
| `year_span_days`, `leap_days_before` | `gregorianYearSpanDays`, `leapDaysBefore` |
| `$sum`, `$difference`, `$product`, `$remainder_e`, `$quotient_e` | `AdditionFn`, `SubtractionFn`, `MultiplicationFn`, `RemainderFn`, and division-free rewrites (below) |
| `$less` … `$greatereq` | `lessThan` … `greaterThanOrEqualTo` |

The original has no temporal-order relation of its own and no time-indexed
facts, so it has nothing that `holdsDuring` would replace.  The core instead
connects day indices to SUMO's `earlier` and `meetsTemporally` relations.

## Changes from the original formulas

Each change is a reformulation of the original, not a weakening.
`scripts/verify_reformulations.py` checks every one of them exhaustively against
the original definitions and Python's `datetime`:

* **No division.**  Sigma-rs translates `DivisionFn` to real division and keeps
  `FloorFn` of a real as a real.  So the theory avoids division throughout:
  * Zeller's congruence uses multiplication by inverses modulo 7.
  * `leapDaysBefore` is multiplied through by 400.
  * Time normalization carries whole days, using a table of the minute at which
    each hour begins.
* **Year spans as cases.**  The accelerators need the number of days in a
  span of 1, 4, 10, 100 or 400 years.  They get it from case lemmas whose
  conclusion is a constant, selected by the remainders of the first year.  The
  original uses a closed form, which a prover can only use after solving an
  equation.
* **Biconditionals split into two implications.**  An existential on one side
  became a conditional forward rule.
* **Prover-friendly comparisons.**  Antecedents use non-strict comparisons and
  consequents use strict ones.  No antecedent has an equation between two
  arithmetic terms.  These are the forms Vampire's superposition calculus can
  use with arithmetic.
* **`FloorFn` on Integer arguments.**  An integer-valued sum that is passed to an
  `Integer` argument is wrapped in `FloorFn`, the identity on integers.  This
  satisfies Sigma-rs's type checker.
* **SInE dependency facts.**  `relatedInternalConcept` facts (an
  `EquivalenceRelation` in Merge.kif) link each relation to the relations its
  definition uses.  Without them, Sigma-rs's SInE preselection leaves out
  axioms that a proof needs.

## Validation

Everything here was run with Sigma-rs **2.4.1** and Vampire **5.0.1**.

```
sumo --kb TEMPORAL validate -f Merge.kif -f Mid-level-ontology.kif \
     -f temporal-structural.kif -f temporal-core.kif \
     -f temporal-accelerators.kif -f temporal-anchors.kif
```

The four theory files report 0 errors.  The 29 errors in the report all belong to
Merge.kif and Mid-level-ontology.kif, which give the same 29 without this
theory.  The 22 warnings in `temporal-structural.kif` are deliberate: the
month-length rules do not use their year argument.

### Consistency

`sumo audit` was run on each theory file with the subprocess backend, a 60 s
timeout and batches of 25 sentences (`results/audit.txt`).  No contradiction
was found in any neighbourhood, and each one reached the time limit
without saturating.  As Sigma-rs itself says, this does not certify the theory consistent.

Large SInE selections (`--full-kb`, or budgets of several thousand axioms) used
to report `ContradictoryAxioms`, from Merge.kif and MILO alone.  The
contradictions found are now fixed in SUMO:

* the `CubicFoot` and `SquareUnitFn` axioms, which equated a volume or an area
  with a length;
* `MereologicalProductFn`, which was total, so that any two objects overlapped;
* the `CenterOfPlanetFn`, `SquareRootFn` and `RemainderFn` axioms, which had no
  domain guards (see `bugreports/`, defect 8);
* `FutureFn` and `PastFn` of an interval that ends at `PositiveInfinity` or
  begins at `NegativeInfinity`.

With current SUMO, a full-KB query that does not follow from the axioms
reaches a 900 s limit with Vampire's portfolio, in both TFF and FOF, without
finding a contradiction.  As above, that does not prove the KB consistent.

### Tests

`results/sigma_rs_results.csv` holds, for each of the 212 tests, the
Sigma-rs status, the time, and the original result.  The tests were run with
`sumo test` (SInE preselection, TFF translation and the KB's autoscaling
budget), a 60 s limit, the subprocess backend and `scripts/vampire-temporal`.  The
original results come from the T3 theory with Vampire's CASC portfolio at 60 s
(`results/original_vampire_results.json`, extracted from the original's
`raw_results/`).

| Tests | Original T3: Theorem | Same result here | Original T3: Unknown | Same result here |
|---|---|---|---|---|
| ground (200) | 165 | 85 | 35 | 34 (1 is now proved) |
| quantified_T1 (6) | 6 | 4 | 0 | – |
| quantified_T2 (6) | not run in the original | 4 proved | | |

**The requirement that every test give the original result is not met.** 80 of the 165
ground conjectures the original proves, and 2 of the 6 quantified ones, time
out here.  Every conjecture is true.  Each failed test that was examined proves in under
2 s when Vampire is given only this theory's axioms.  What makes them fail is the
problem Sigma-rs builds: SInE adds 200 to 1,300 Merge/MILO axioms to the
roughly 350 calendar axioms.  Vampire's arithmetic search then depends on
clause order.  Delta-debugging showed that a single unrelated Merge axiom (for
example `rangeSubclass(X,Y) => instance(X,Function)`) can turn a 0.2 s proof into
a timeout.  The worst-hit families are:

* the weekday tests (`wk_*`), which need Zeller's congruence;
* the long multi-step normalizations (`accel_*`, `mix_*`, `large_*`, `scale_*`);
* the scheduling queries (`sch_last_*`).

Month-by-month normalization, leap-year definitions and the short forward
and backward steps pass throughout.


## Running the tests

```
# KB = Merge + MILO + the four theory files, defined in config.xml, then:
sumo -c --kb TEMPORAL load
SUMO=sumo VAMPIRE=/path/to/vampire scripts/run_tests.sh TEMPORAL results.csv tests
# or one test:
VAMPIRE=/path/to/vampire sumo --kb TEMPORAL test --backend subprocess \
     --vampire scripts/vampire-temporal --lang tff tests/ground/test_ny_fwd.kif.tq
```

`scripts/vampire-temporal` keeps every argument Sigma-rs passes to Vampire,
including Sigma-rs's time slice, and changes only the proof strategy:

* four fifths of the slice run Vampire's ALASCA linear-arithmetic calculus,
  once on the problem as given and three times on shuffled clause orders;
* the last fifth runs the CASC portfolio that the original experiments used.

Use the subprocess backend.  The embedded prover of Sigma-rs 2.3–2.4.1 does
not prove these problems; see `bugreports/`.

Every test names the files it needs with the TQ meta-predicate `(file F)`.  The
ground and quantified tests name `Merge.kif`, `Mid-level-ontology.kif` and the
four theory files: exactly the TEMPORAL knowledge base above.  `tff2tq.py`
writes these lines.

## Word problems

`tests/wordproblems/` holds 100 everyday time and date word problems ("My loan
is due in 90 days ... On what date is the loan due?") formalized in SUMO with
this theory:

* `WPnnn_slug.kif.tq` is a problem: its sentences, the rules it needs that SUMO
  lacks, and the question as a conjecture that is true of the expected answer.
* `core/WPnnn_core.kif.tq` is the calendar or clock computation the answer rests
  on, by itself.
* `background.kif` holds the general rules the problems share (day offsets,
  clock times of processes, business days, holiday dates, age).  Load it with
  the theory, `Merge.kif`, `Mid-level-ontology.kif`, and the three SUMO files
  whose terms the problems use: `Media.kif` (holidays),
  `FinancialOntology.kif` (loans) and `TransportDetail.kif` (parking).
* `nl2kif-temporal-tests.txt` is every sentence with its SUO-KIF translation in
  the test format of nl2kif-rs, which keeps a copy as `tests/temporal-tests.txt`.

The problems use SUMO's own terms wherever SUMO has one, such as `duration`,
`starts`, `finishes`, `birthdate`, `birthday`, `ChristmasDay`, `Loan`,
`maturityDate`, `Renting` and `transactionAmount`.  A problem adds a relation
only for an idea SUMO has no term for, or, in a few cases, where Sigma-rs
cannot translate SUMO's form (`ageInYearsOn` stands for `age` inside
`holdsDuring`); the report lists each one and why.

Each test names the files it needs with `(file F)`: `Merge.kif`,
`Mid-level-ontology.kif` and the four theory files; for a problem (not its
core computation) also `background.kif`; and `Media.kif`,
`FinancialOntology.kif` or `TransportDetail.kif` when the problem uses a term
that file defines.  `run_wordproblems.sh` stops if a test names a file it
does not load, and with `TQFILES=1` runs each test against a knowledge base of
exactly its own files.

All of these are generated by `scripts/wordproblems.py` from the table in
`scripts/wordproblems_data.py`.  `scripts/run_wordproblems.sh` runs them with
the embedded and subprocess Vampire backends;
[wordproblems-report.md](wordproblems-report.md) gives the results and the
reason for each failure.

The word problems found one error in this theory, now fixed.  The bridge to
`earlier` made a day `earlier` than the next day.  In SUMO, `earlier` excludes
`meetsTemporally`, so the bridge now requires the days to be two or more
apart.  They also found four defects in SUMO, now fixed there: the same
error for years, months and days, two axioms of Merge.kif and one of
Mid-level-ontology.kif that refuted problems by themselves.  For an older
Merge.kif, `run_wordproblems.sh` corrects its copy.

## Publishing

`./update.sh` makes this directory a git repository of its own (starting from
the history in `temporal-history.bundle`), creates the GitHub repository the
first time, and commits and pushes every later change.  `./update.sh --help`
lists its options.

## Scripts

* `tff2tq.py` converts the original conjecture files into `.kif.tq` tests.
* `wordproblems.py` generates the word-problem tests, `run_wordproblems.sh` runs them, and
  `wordproblems_report.py` writes `wordproblems-report.md` from the results.
* `build_anchors.py` generates the anchors and checks each one with `datetime`.
* `verify_reformulations.py` runs the exhaustive equivalence checks.
* `kifgen.py` is a pretty printer.
* `sine_sim.py` simulates Sigma-rs's SInE selection, for finding missing axioms.
* `dump_problems.sh` writes the TPTP problem Sigma-rs generates for each test.
* `run_tests.sh` and `vampire-temporal` run the test suite.
* The other scripts (`defloor.py`, `refloor.py`, `drop_test.sh`, …) are
  experiment helpers that were used during development.
