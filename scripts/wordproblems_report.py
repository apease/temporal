#!/usr/bin/env python3
"""Write wordproblems-report.md from the results of scripts/run_wordproblems.sh.

Usage: scripts/wordproblems_report.py [RESULTS.csv] [REPORT.md]
       (default: results/wordproblems_results.csv, wordproblems-report.md)

The per-problem reason for a failure is decided from the results (does the
core computation prove by itself? does the problem prove with the computation
asserted?) unless NOTES below gives it for that problem.
"""
import csv
import sys
from collections import Counter, defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from wordproblems_data import PROBLEMS as _PROBLEMS  # noqa: E402

PROBLEMS = sorted(_PROBLEMS, key=lambda p: p["id"])

CATEGORY = {
    "proved": "Proved",
    "formalization": "Formalization wrong or partial (too hard to fix)",
    "missing": "Information missing from SUMO or the temporal theory",
    "slow": "Proving takes too long",
    "other": "Other",
}

# id -> (category, note).  The category applies when the full problem is not
# proved; the note is shown either way.
NOTES = {
    "WP002": ("missing", "The walking time is distance / speed (5 / 2.3 h). SUMO has no "
              "rule relating SpeedFn, a path's length and a duration, so the problem "
              "states one; it needs real division and CeilingFn, which Sigma-rs leaves "
              "as reals, and the prover cannot connect a real to the integer clock "
              "arithmetic." + " The assisted test is refuted by its axioms alone (U): Sigma-rs translates RemainderFn to $remainder_t, but SUMO's RemainderFn takes the sign of the divisor ($remainder_f), and the two disagree on the negative clock offset (defect 10)."),
    "WP007": ("other", "A duration stated with SUMO's (duration (WhenFn ?P) (MeasureFn ?N UNIT)) has a real number, which Sigma-rs cannot pass to the theory's integer clockTimeAddition (bugreports/ defect 9)."),
    "WP014": ("other", "A duration stated with SUMO's (duration (WhenFn ?P) (MeasureFn ?N UNIT)) has a real number, which Sigma-rs cannot pass to the theory's integer clockTimeAddition (bugreports/ defect 9)."),
    "WP052": ("other", "A duration stated with SUMO's (duration (WhenFn ?P) (MeasureFn ?N UNIT)) has a real number, which Sigma-rs cannot pass to the theory's integer dayOffset (bugreports/ defect 9)."),
    "WP062": ("other", "A duration stated with SUMO's (duration (WhenFn ?P) (MeasureFn ?N UNIT)) has a real number, which Sigma-rs cannot pass to the theory's integer dayOffset (bugreports/ defect 9)."),
    "WP093": ("other", "A duration stated with SUMO's (duration (WhenFn ?P) (MeasureFn ?N UNIT)) has a real number, which Sigma-rs cannot pass to the theory's integer dayOffset (bugreports/ defect 9)."),
    "WP054": (None, "The assisted test is refuted by its axioms alone (U): Sigma-rs translates RemainderFn to $remainder_t, but SUMO's RemainderFn takes the sign of the divisor ($remainder_f), and the two disagree on the negative clock offset (defect 10)."),
    "WP077": (None, "The assisted test is refuted by its axioms alone (U): Sigma-rs translates RemainderFn to $remainder_t, but SUMO's RemainderFn takes the sign of the divisor ($remainder_f), and the two disagree on the negative clock offset (defect 10)."),
    "WP021": ("missing", "Merge.kif relates RelativeTimeFn only for a few zone pairs, in "
              "one direction, with no rule for a time of day in another zone; it has no "
              "mapping from a city to its time zone and no daylight saving time."),
    "WP081": ("missing", "As WP021: no usable time-zone arithmetic in SUMO."),
    "WP037": ("missing", "The race time is distance x pace (26.2 x 8.5), real "
              "arithmetic, as in WP002. With an older Mid-level-ontology.kif the "
              "problem is refuted by its axioms alone, through the unguarded "
              "StreetAddressFn axioms (now fixed in SUMO)."),
    "WP038": ("slow", "Distance / speed is stated without division "
              "(V x M = 60 x L), as the theory avoids DivisionFn."),
    "WP039": ("formalization", "Formalized only as 'October 2027 has a fifth Friday'. "
              "'How many' needs the count itself, which SUMO cannot express without a "
              "cardinality of a class of days (CardinalityFn over a set the prover "
              "would have to enumerate)."),
    "WP040": ("slow", "The answer 'August only' needs 12 weekday computations, 11 of "
              "them negative (the 13th is not a Friday)."),
    "WP045": ("formalization", "Checks that buses arrive at 7:45 and 8:10 and that the "
              "wait is 10 minutes, but not that no bus comes between 8:00 and 8:10 "
              "(minimality needs a negative over all K)."),
    "WP056": ("formalization", "Checks that both swim on December 20, but not that it is "
              "the first such day (minimality)."),
    "WP065": (None, "The sentence defining business days is not in the problem: the "
              "rule is background.kif's businessDayCount (BG6)."),
    "WP084": ("slow", "Needs Christmas 2027 not to be a Monday as well as Christmas 2028 "
              "to be one."),
    "WP085": ("slow", "Needs eight negative weekday computations (2027-2033) before 2034."),
    "WP086": ("slow", "Needs the weekday of January 1 and the leap status of every year "
              "from 2027 to 2037."),
    "WP087": ("formalization", "'Last business day of the month' is not formalized; the "
              "question checks only the weekdays of October 29-31, 2027."),
    "WP088": ("formalization", "'Paid on the 15th and the last business day' is not "
              "formalized; the question checks only the weekdays of January 15, 29 and "
              "31, 2027."),
    "WP096": (None, "'Stays home on every weekday' is counted with background.kif's "
              "businessDayCount (BG6); the sentence itself is not formalized."),
}


def load(path):
    res = defaultdict(dict)
    with open(path) as f:
        for row in csv.DictReader(f):
            res[row["test"]][(row["kind"], row["backend"])] = (row["status"], float(row["seconds"]))
    return res


ABBR = {"Theorem": "T", "Timeout": "-", "Hang": "H", "Unsatisfiable": "U", "Error": "E",
        "GaveUp": "-"}


def cell(r, kind, backend):
    st = r.get((kind, backend))
    if st is None:
        return " "
    s = ABBR.get(st[0], st[0])
    return f"T {st[1]:.0f}s" if s == "T" else s


def proved(r, kind, backends=("subprocess", "portfolio", "embedded")):
    return any(r.get((kind, b), ("",))[0] == "Theorem" for b in backends)


def classify(p, r):
    cat, note = NOTES.get(p["id"], (None, ""))
    if proved(r, "full"):
        return "proved", note
    if any(r.get(("full", b), ("",))[0] == "Unsatisfiable" for b in ("subprocess", "portfolio")):
        return "other", note
    if cat:
        return cat, note
    if not proved(r, "core"):
        auto = "The calendar or clock computation alone does not prove within 60 s."
    elif proved(r, "assisted"):
        auto = ("The computation proves alone, and the problem proves when the computation "
                "is asserted; together they exceed 60 s.")
    else:
        auto = ("The computation proves alone, but the reasoning about the situation "
                "(start and end minutes, day offsets, holiday rules) does not prove "
                "within 60 s even with the computation asserted.")
    return "slow", (note + " " + auto).strip()


INTRO = """# Temporal word problems in SUMO: formalization and test report

This report covers the 100 time and date word problems of
`time_date_word_problems.md` (sigma-rs repository): their translation into
SUMO with this calendar theory, and the results of proving them with Sigma-rs
and Vampire.  It is generated by `scripts/wordproblems_report.py` from
`results/wordproblems_results.csv`.

## Method

Each problem is formalized in `scripts/wordproblems_data.py`, from which
`scripts/wordproblems.py` generates three tests (`tests/wordproblems/`):

* **full** (`WPnnn_slug.kif.tq`): the problem's sentences as SUO-KIF
  assertions, any rule the problem needs that SUMO lacks, and the question as a
  conjecture that is true of the expected answer.  A question that asks for a
  value is checked against the expected value (for example
  `(instance LoanDueDay (DayFn 1 (MonthFn February (YearFn 2027))))`), because
  Sigma-rs's `test` command proves a conjecture rather than finding an
  answer binding.
* **core** (`core/WPnnn_core.kif.tq`): the calendar or clock computation the
  answer rests on, by itself (for example
  `(gregorianDayIndexDate 92 11 2026 (DayFn 31 (MonthFn January (YearFn 2027))))`).
* **assisted** (`assisted/WPnnn_assisted.kif.tq`): the full problem with the
  core computation asserted.  It is a diagnostic: it shows whether the rest of
  the reasoning goes through once the arithmetic is done.

Comparing the three shows where a failure lies: in the calendar arithmetic,
in the reasoning about the situation, or only in doing both at once.

The knowledge base is SUMO's Merge.kif, Mid-level-ontology.kif, Media.kif
(holidays), FinancialOntology.kif (loans) and TransportDetail.kif (parking);
the four `temporal-*.kif` files; and `tests/wordproblems/background.kif`,
which holds the general rules the problems share:

* the clock arithmetic of a process: its start minute, its `duration` and the
  minute that follows it;
* `dayOffset`: one day is N days after another, with its rules to and from
  dates and weekdays;
* `businessDayCount`, and `age` on a given day from a `birthdate`;
* the dates of the US holidays (Thanksgiving, Memorial Day, Labor Day, and
  so on), and of any day of a recurring day-of-month class such as SUMO's
  `(DayFn 25 December)`;
* the last day of a process measured in whole days or weeks.

The formalizations use SUMO's own terms wherever SUMO has one; the next
section lists the few relations the tests add, and why.

Every test was run with `sumo test --lang tff` (SInE preselection, TFF
translation), a 60 s prover limit and three Vampire configurations:

* **sub**: `--backend subprocess`, Sigma-rs's default single Vampire strategy
  (`--mode vampire`);
* **port**: `--backend subprocess --vampire-portfolio`, Vampire's CASC
  portfolio;
* **emb**: `--backend embedded`, the Vampire linked into Sigma-rs (full and
  core tests only).

Software: Sigma-rs 2.4.1 (source build at `beaf651`), Vampire 5.0.0.
`scripts/run_wordproblems.sh` reproduces every run.
"""

TERMS = """## SUMO terms, and the relations the tests add

Each problem is stated with SUMO's own vocabulary where SUMO has a term for the
idea, for example:

| Idea | SUMO term used |
|---|---|
| how long a process lasts | `(duration (WhenFn ?P) (MeasureFn ?N MinuteDuration))` (also `DayDuration`, `WeekDuration`, `MonthDuration`) |
| the first and the last day of a process | `(starts ?DAY (WhenFn ?P))`, `(finishes ?DAY (WhenFn ?P))` |
| a person's birth date and birthday | `birthdate`, `(birthday ?P (DayFn 14 March))` |
| a holiday | `ChristmasDay`, `USThanksgivingDay`, `USHoliday`, `FixedHoliday`, `MoveableHoliday` (Media.kif) |
| a loan and its due date | `Loan`, `maturityDate` (FinancialOntology.kif) |
| a distance, a speed, a pace | `path`, `length`, `(measure ?P (SpeedFn ...))` |
| a weight | `(weight ?X (MeasureFn 6 PoundMass))` |
| what a rental costs | `Renting`, `transactionAmount` |

New holidays are defined the way Media.kif defines `ChristmasDay`, for
example `(subclass USIndependenceDay (DayFn 4 July))`.

A problem adds a relation of its own only for an idea SUMO has no term for:

| Relation | Problems | Why SUMO's terms are not enough |
|---|---|---|
| `dayOffset` | many | a day ?N days after another.  It abbreviates `(duration (TimeIntervalFn (BeginFn ?D1) (BeginFn ?D2)) (MeasureFn ?N DayDuration))`, which background.kif states as its meaning, and also covers 0 and negative ?N |
| `ageInYearsOn` | 42, 43, 74 | a person's age on a given day.  It means `(holdsDuring ?DAY (age ?P (MeasureFn ?N YearDuration)))`, which background.kif states, but `holdsDuring` takes a formula, and Sigma-rs leaves such axioms out of FOF and TFF problems (defect 9) |
| `businessDayCount` | 27, 50, 65, 96 | counting the business days in a span |
| `scheduledRepaymentDay` | 1 | the due date before it is moved off a weekend; the date after that is `maturityDate` |
| `dailyRentInDollars` | 8 | `contractedRentalPrice` prices a class of objects under an `Agreement`, not one object |
| `nthDose`, `nthMeetingDay`, `nthWateringDay` | 34, 35, 55 | the ?K-th occurrence of a recurring event (`frequency` gives the interval, but not an ordinal) |
| `fiscalQuarterOf` | 53 | `QuarterFn` names calendar quarters of a `Year`, not fiscal quarters |
| `centuryOfYear` | 57 | `CenturyDuration` is a unit of time, not the numbered century of a year |
| `twelveHourReading` | 59 | how a time reads on a 12-hour clock (`PostMeridiem` is used) |
| `dayLengthInHours`, `clockSetbackHours` | 80 | SUMO says every `Day` lasts one `DayDuration`, so a 25-hour civil day cannot be stated with `duration` |
| `spansClockChange` | 78, 79 | a clock change during a process |
| `monthOffset` | 83 | a date a number of months earlier or later |
| `observedOn` | 63, 64 | the day a holiday is observed; SUMO's `observesHoliday` says who observes it |
| the clock, schedule and count relations of single problems | 13, 25, 45, 49, 54, 60, 61, 65, 66, 73, 76, 89, 90, 91 | opening hours, work schedules, bus timetables, clock drift, chimes, how many snoozes or episodes, and the like |
| `USDaylightSavingTimeStartDay`, `USDaylightSavingTimeEndDay` | 22, 23, 80 | SUMO has no daylight saving time |

"""

WORKAROUNDS = """## Defects found, and the workarounds used

### In the temporal theory (fixed)

* `temporal-core.kif` made day N of a month `earlier` than every later day,
  including day N+1.  In SUMO, `earlier` means the first interval ends strictly
  before the second begins, but consecutive days meet (`meetsTemporally`).
  So any problem with two consecutive days was refuted by its axioms alone.  The
  bridge now requires the days to be at least two apart.

### In SUMO (fixed)

These defects are fixed in SUMO itself (ontologyportal/sumo).  For an older
Merge.kif, `scripts/run_wordproblems.sh` builds the knowledge base from a copy
with fixes 1 to 3 applied; it skips any fix the Merge.kif already has.

1. **`beforeOrEqual`.**  The axiom
   `(=> (or (before ?P1 ?P2) (equal ?P1 ?P2)) (beforeOrEqual ?P1 ?P2))` gets
   its `TimePoint` guards.  Without them every object becomes a `TimePoint`
   (see Sigma-rs defect 5 below).
2. **`TimeIntervalFn`.**  The axiom that gives `(TimeIntervalFn ?P1 ?P2)` its
   `BeginFn` and `EndFn` gets the condition `(before ?P1 ?P2)`.
   `TimeIntervalFn` is total, so `(TimeIntervalFn ?P ?P)` would be an interval
   beginning and ending at `?P`, which contradicts
   `(before (BeginFn ?I) (EndFn ?I))`.
3. **`earlier` for years, months and days.**  Merge.kif says that consecutive
   years, months and days of a month meet.  It also says that a later year, the
   next month, or a later day of the same month is `earlier`, which excludes
   meeting.  The `YearFn` and `DayFn` axioms now apply only two or more apart,
   and the `MonthFn` successor axiom concludes `meetsTemporally`.  Before this
   fix, Vampire's portfolio refuted 24 of the problems other than WP037
   from their axioms alone.
4. **`StreetAddressFn`** (Mid-level-ontology.kif).  Its two axioms had no
   domain guards.  The function is total, so the first made every object a
   `postContactSite`, and so a `PostalPlace` and an `Artifact`; that
   refuted WP037, whose runner is an `Organism`.  The axioms now state the
   function's domains.  This one is not in the runner; WP037's full and
   assisted results come from a run with the fixed SUMO.

### In Sigma-rs 2.4.1 (see `bugreports/README.md`)

* **Defect 4: a top-level `forall` in a query becomes `exists`.**  A universally
  quantified question is proved vacuously.  So no question here starts with
  `forall`: the things a question is about are named as constants, and the
  universally quantified facts are stated as axioms.
* **Defect 5: domain guards missing** from implications with a disjunctive
  antecedent (Merge.kif patch 1 above).
* **Defect 6: embedded Vampire loops forever** in `TautologyDeletionISE::sort`
  and ignores its time limit.  The runner kills it after LIMIT + 30 s; this is
  status `H`.
* **Defect 7: LMDB reader slots leak** when `sumo` is killed.  The runner gives
  each run its own copy of the database.
* **Real typing (defect 9).**  The number in `MeasureFn` is a `RealNumber`,
  and `FloorFn` becomes TPTP's `$floor`, whose value is also `$real`.  So a rule
  cannot pass a duration stated with SUMO's `(duration (WhenFn ?P) (MeasureFn ?N
  MinuteDuration))` to a relation of the theory that takes an `Integer`, such
  as `clockTimeAddition` or `dayOffset`.  Sigma-rs then makes a separate
  real-valued copy of that relation, which no other axiom uses.  The problems
  that add a duration to a clock time or count days from one (WP007, WP014,
  WP052, WP062, WP093) are stated with SUMO's terms anyway; their assisted
  tests, which proved when the durations were integers, now fail for this
  reason.  `DivisionFn` is typed `$real` for the same
  reason, so the problems avoid division.
* **RemainderFn has the wrong sign (defect 10).**  Sigma-rs translates
  `RemainderFn` to `$remainder_t`, which takes the sign of the dividend; SUMO's
  takes the sign of the divisor (`$remainder_f`).  With the Integer guards now
  in Merge.kif, SUMO's axiom relating `RemainderFn` to `FloorFn` then
  contradicts the translation for any negative number, and the assisted tests
  of WP002, WP054 and WP077, which subtract minutes, are refuted by their
  axioms alone (U).
* **`holdsDuring` is dropped (defect 9).**  Axioms that use it never reach the
  prover, so a person's age on a day is stated with `ageInYearsOn`.
* **SInE leaves out the clock-arithmetic rules** unless
  `SIGMA_PINNED_OWNERSHIP_DISABLE=1` is set; the runner sets it.
* **The default strategy is weak.**  Sigma-rs's default `--mode vampire` single
  strategy proves far fewer of these problems than Vampire's CASC portfolio
  (`--vampire-portfolio`).  See the counts below.
"""


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "results/wordproblems_results.csv"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "wordproblems-report.md"
    res = load(csv_path)

    rows, cats = [], Counter()
    for p in PROBLEMS:
        r = res.get(p["id"], {})
        cat, note = classify(p, r)
        cats[cat] += 1
        rows.append((p, r, cat, note))

    def count(kind, backend):
        return sum(1 for p in PROBLEMS
                   if res.get(p["id"], {}).get((kind, backend), ("",))[0] == "Theorem")

    def any_count(kind, backends):
        return sum(1 for p in PROBLEMS if proved(res.get(p["id"], {}), kind, backends))

    out = [INTRO]
    out.append("## Summary\n")
    out.append("Problems proved, out of 100:\n")
    out.append("| Test | sub | port | emb | any |")
    out.append("|---|---|---|---|---|")
    for kind in ("full", "core", "assisted"):
        emb = str(count(kind, "embedded")) if kind != "assisted" else "not run"
        out.append(f"| {kind} | {count(kind, 'subprocess')} | {count(kind, 'portfolio')} | "
                   f"{emb} | {any_count(kind, ('subprocess', 'portfolio', 'embedded'))} |")
    out.append("")
    out.append("Outcome of each full problem:\n")
    out.append("| Outcome | Problems |")
    out.append("|---|---|")
    for key, label in CATEGORY.items():
        ids = [p["id"] for p, _, c, _ in rows if c == key]
        out.append(f"| {label} | {len(ids)}: {', '.join(i[2:] for i in ids)} |")
    out.append("")
    slow = [(p, r) for p, r, c, _ in rows if c == "slow"]
    core_fail = sum(1 for p, r in slow if not proved(r, "core"))
    assisted_ok = sum(1 for p, r in slow if proved(r, "core") and proved(r, "assisted"))
    neither = len(slow) - core_fail - assisted_ok
    out.append(f"""Of the {len(slow)} problems that take too long:

* in {core_fail}, the calendar or clock computation alone does not prove within
  60 s;
* in {assisted_ok}, the computation proves alone and the problem proves once the
  computation is asserted.  The prover cannot do both within the limit;
* in {neither}, the computation proves alone, but the problem does not prove
  even with it asserted.  The reasoning about the situation (start and end
  minutes, day offsets, holiday rules) is what takes too long.

No problem failed because its formalization was found to be wrong.  The
formalizations classed as "wrong or partial" are deliberately partial: they
check the answer without expressing all of the question (a count, a "first",
an unformalized rule).
""")
    out.append(TERMS)
    out.append(WORKAROUNDS)
    out.append("""## Per-problem results

Status: `T Ns` proved in N seconds, `-` time limit, `H` hung (killed),
`U` refuted by the axioms alone (an inconsistency), blank not run.
""")
    out.append("| Problem | Expected answer | Full sub | Full port | Full emb | Core sub | "
               "Core port | Core emb | Assisted sub | Assisted port | Outcome | Notes |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p, r, cat, note in rows:
        cells = [cell(r, k, b) for k, b in (("full", "subprocess"), ("full", "portfolio"),
                                             ("full", "embedded"), ("core", "subprocess"),
                                             ("core", "portfolio"), ("core", "embedded"),
                                             ("assisted", "subprocess"), ("assisted", "portfolio"))]
        answer = p["answer"].replace("|", "/")
        out.append(f"| {p['id']} {p['slug']} | {answer} | " + " | ".join(cells)
                   + f" | {CATEGORY[cat]} | {note} |")
    out.append("")
    out.append("""## Recommendations

* **Look for more axioms like SUMO fixes 1 and 4.**  An implication whose
  variables are guarded only through a function's or a disjunction's domains
  gets no guard from Sigma-rs, and over a total function it can refute any
  problem that selects it.
* **Sigma-rs:**
  * keep a top-level `forall` in a conjecture (defect 4);
  * add domain guards to implications with a disjunctive antecedent (defect 5);
  * make the embedded backend obey its time limit (defect 6);
  * reclaim stale LMDB readers (defect 7);
  * make `--vampire-portfolio`, or a strategy schedule like
    `scripts/vampire-temporal`, the default for arithmetic problems.
* **Adopt background.kif's rules into SUMO or the theory.**  `dayOffset`, the
  clock rules for a process's `duration`, the dates of the US holidays and the
  day-of-month-class rule are general, and almost every word problem needs them.
* **Time zones and daylight saving time** need a theory of their own: a
  UTC offset per zone and date, cities in zones, and the US DST rule.
""")
    text = "\n".join(out)
    assert text.isascii()
    with open(out_path, "w") as f:
        f.write(text)
    print(f"wrote {out_path}: " + ", ".join(f"{k} {v}" for k, v in cats.items()))


if __name__ == "__main__":
    main()
