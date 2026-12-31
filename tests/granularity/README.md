# Granularity and identity tests

Tests for `../../granularity.kif`, a SUMO formalization of Pease and Rose,
"Substances, Objects, Granularity, and Identity" (2026): substance and
process granularity (`substanceCorpuscle`, `processCorpuscle`,
`temporalGrain`), and identity through time (`ObjectStage`, `stageOf`,
`stageTime`, `continuesAs`, `historicallyContinuous`, `sameObject`,
`sameObjectUnder`, `adoptedIdentityCriterion`, `NonBranchingObject`).

G20-G25 test `../../process-granularity.kif`, the survey of every SUMO
Process class as substance-like or object-like with its `processCorpuscle`
(see `../../process-granularity.md`); they need all of SUMO loaded.

`gen.py` writes the `G*.kif.tq` files: edit it, not the tests.  Every test
uses `(holUseModals true)`, so it needs Sigma-rs's possible-worlds THF
translation, and the clock and calendar tests need THF arithmetic and
THA-Vampire.

## Running

```bash
K=~/workspace/sumo
sumo --db gran.lmdb load -f $K/Merge.kif -f $K/Mid-level-ontology.kif \
  -f "$K/Elements&Molecules.kif" -f $K/Languages.kif -f $K/Transportation.kif \
  -f ~/workspace/temporal/granularity.kif
SIGMA_PINNED_OWNERSHIP_DISABLE=1 sumo --db gran.lmdb test --backend tha \
  --thf-arith true --modal true --timeout 60 tests/granularity/G*.kif.tq
```

For G20-G25, load every SUMO file (except tinySUMO.kif and
tinyIntSUMO.kif) with `granularity.kif` and `process-granularity.kif`.

`SIGMA_PINNED_OWNERSHIP_DISABLE=1` is needed: with pinned-owner SInE
selection on, the `temporalGrain` axioms are left out and G04 and G07 fail.

## Results (2026-12-29)

`sumo` 2.4.5 (`caacf76`, branch `feat/thf-arith`), THA-Vampire
(`~/.sigmakee/bin/vampire-tha`), 60 s per test.  **18 of 19 pass**: 13 of
14 theorems proved, every proof using the negated conjecture, and none of
the 5 controls proved.

| test | shows | expected | result |
|---|---|---|---|
| G01 | a molecule of a water sample is not water | proved | proved, 4 s |
| G02 | every water sample has a water molecule part | proved | proved, 3 s |
| G03 | a 21-molecule cluster is not, as such, water | proved | proved, 5 s |
| G04 | 14:02-14:07 of a 14:00-14:10 walk is walking (clock arithmetic) | proved | proved, 14 s |
| G05 | a one-second step of the walk is walking | control | not proved |
| G06 | every walk has a step (`processCorpuscle`) | proved | proved, 3 s |
| G07 | half a search is searching; no proper part of finding is finding | proved | proved, 15 s |
| G08 | Ship of Theseus, continuity criterion: the new plank is part of the ship in 1700 (`holdsDuring`) | proved | proved, 15 s |
| G09 | the ship rebuilt from the old planks is the original | control | not proved |
| G10 | Alice (continuity) believes the repaired ship is the original (`believes`) | proved | proved, 7 s |
| G11 | Bob (material) believes the repaired ship is the original | control | not proved |
| G12 | two stages of Jane in 2026 that are both Jane are one stage (`Necessity`) | proved | **timeout** |
| G13 | a divided flatworm continues as two worms, consistently | proved | proved, 4 s |
| G14 | the two halves are the same worm | control | not proved |
| G15 | a flatworm can possibly divide (`Possibility`) | proved | proved, 4 s |
| G16 | Old English is continuous with American and British English | proved | proved, 2 s |
| G17 | Middle English (1100-1499, a `TimeIntervalFn` span) was French-influenced, so English was in 1390 (calendar arithmetic) | proved | proved, 7 s |
| G18 | same VIN, legal criterion: the garage car is the 1967 Mustang | proved | proved, 6 s |
| G19 | the same without an adopted criterion | control | not proved |

**G12** failed because SInE never selected the fact `(nonBranchingIdentity
Mammal)` (now `(subclass Mammal NonBranchingObject)`) from `granularity.kif`, although it selects the rule that uses it
(the fact is there with `--full-kb`, and `--scope` does not change the
selection).  With the fact repeated in the test, G12 is proved in 6 s.  This
is a Sigma-rs selection gap, not a fault in the axioms; it is fixed by
ontologyportal/sigma-rs#317, with which G12 is proved in 6.7 s.

## Notes on the formalization

- SUMO's clock and calendar functions (`YearFn`, `DayFn`, `HourFn`,
  `MinuteFn`, `SecondFn`) denote classes of intervals, so the tests name a
  year with `(instance Year1700 (YearFn 1700))`, and `processClockSpan` and
  `SecondOfDayFn` take the classes.
- Durations follow Merge.kif's idiom: a variable equal to the `MeasureFn`
  term, not the term itself as an argument.
- Two kinds of axiom are restated first-order because the modal THF
  translation drops or struggles with their general forms:
  `SingleValuedRelation` for `stageOf` and `stageTime` (Merge.kif states it
  with row variables, which the translation leaves out; G18 needs it), and
  the stage-to-object bridge for every `temporalPart` of a stage's time
  (Merge.kif's rule quantifies over formulas; without the first-order form
  G17 times out even at 180 s).
- The modal systems are Sigma-rs's defaults: `Necessity` is T, `believes` is
  D, `holdsDuring` is K.  A test's facts hold only in the actual world, so a
  belief about the Ship of Theseus has to include the facts the believer
  relies on (G10, G11).

## Results with the process survey (2026-12-29, evening)

`SubstanceLikeProcess` and `ObjectLikeProcess` are classes: the survey states
`(subclass Walking SubstanceLikeProcess)`, and non-branching identity is the
class `NonBranchingObject`.  The machine was heavily loaded by other jobs
(load average 15-23), so timeouts vary from run to run.

| test | small KB (G01-G19) | all of SUMO + survey |
|---|---|---|
| G02, G06, G10, G13, G15, G16, G18 | proved | proved |
| G01, G03, G17 | proved | timeout |
| G12 | proved in one run, timeout in another | proved |
| G04, G08 | proved in one run, timeout in another | timeout |
| G07 | timeout | timeout |
| G05, G09, G11, G14, G19 (controls) | not proved | not proved |
| G20, G25 | - | proved |
| G21 | - | timeout at 60 s, proved in 50 s at 120 s |
| G22 | - | timeout (its problem has 4187 axioms) |
| G23, G24 (controls) | - | not proved |

Every proof uses the negated conjecture, and none uses the inconsistent
`increasesLikelihood` axioms (below).

- **G12** now passes on all of SUMO: SInE reaches
  `(subclass Mammal NonBranchingObject)` through `Mammal`, where it never
  reached the unary fact `(nonBranchingIdentity Mammal)`.
- **G07** fails because SInE selects `(subclass Discovering ObjectLikeProcess)`
  and `(processCorpuscle Discovering Perception)` but not the
  `ObjectLikeProcess` rule.
- **G14**, with the earlier version of the survey, was once proved on all of
  SUMO from a contradiction in the axioms, not from the theory.
  `increasesLikelihood` is irreflexive, and WMD.kif:850 relates two formulas
  by it.  The modal translation treats `increasesLikelihood` as an ordinary
  relation on `$o`, so under THF's Boolean extensionality two formulas with
  the same truth value are one, and the irreflexivity axiom is refuted.  The
  fix belongs in Sigma-rs: give `increasesLikelihood` neighborhood semantics,
  as `Likely` and `doubts` have.

## Substance corpuscles (2026-12-31)

`../../substance-granularity.kif`, generated by
`../../scripts/substance_granularity.py` from
`../../scripts/substance_granularity.tsv`, states the corpuscles
(`substanceCorpuscle`) of 929 of SUMO's 996 Substance classes (961
statements; see `../../substance-granularity.md`).  Corpuscles are SUMO
classes (`WaterMolecule`, `Cell`, `BloodCell`, `Polymer`, ...) or the new
class-valued functions `(AtomFn E)` and `(MoleculeFn S)` in
`granularity.kif`.  G26-G38 test them on all of SUMO with `granularity.kif`,
`process-granularity.kif` and `substance-granularity.kif` (60 s each):

| test | shows | expected | result |
|---|---|---|---|
| G26 | gold has a gold atom part (`AtomFn`) | proved | proved, 12 s |
| G27 | beer has an ethanol molecule part (inherited from AlcoholicBeverage) | proved | proved, 12 s |
| G28 | an ethanol molecule is not ethanol | proved | proved, 27 s |
| G29 | steel has an iron atom part | proved | proved, 15 s |
| G30 | a steak has a cell part | proved | proved, 16 s |
| G31 | a cell of a steak is not beef | proved | **timeout** |
| G32 | a CO2 molecule has atoms of two elements (`MoleculeFn` axiom) | proved | proved, 15 s |
| G33 | sodium chloride has a chlorine atom part | proved | proved, 13 s |
| G34 | hydrogen has a `HydrogenAtom` part (`(AtomFn Hydrogen)` = `HydrogenAtom`) | proved | proved, 15 s |
| G35 | gold has a silver atom part | control | not proved |
| G36 | air has a water molecule part | control | not proved |
| G37 | blood has a blood cell part | proved | proved, 18 s |
| G38 | nine surveyed substances are consistent together | control | not proved |

Every proof uses the negated conjecture.  **G31** fails because SInE leaves
out `(disjoint CorpuscularObject Substance)` (Merge.kif), the one fact it
needs; it times out at 120 s too.
