#!/bin/bash
# run_wordproblems.sh -- run the temporal word problems (tests/wordproblems) through
# Sigma-rs with the embedded and the subprocess Vampire backends.
#
#   scripts/run_wordproblems.sh OUT.csv [TEST.kif.tq ...]
#
# With no tests named, runs every tests/wordproblems/WP*.kif.tq, core/*.kif.tq
# and assisted/*.kif.tq.  Writes one CSV row per test and
# backend: test,kind,backend,status,seconds.  status is the SZS status Sigma-rs
# reports, or Hang when the run had to be killed (the prover ignored its time
# limit), or Error.
#
# Environment:
#   SUMO      the sumo executable (default: sumo)
#   KBDIR     the directory holding the SUMO files the tests use: Merge.kif,
#             Mid-level-ontology.kif, Media.kif (holidays), FinancialOntology.kif
#             (loans) and TransportDetail.kif (parking) (default: ~/.sigmakee/KBs)
#   VAMPIRE   the Vampire executable for the subprocess backend (default: vampire)
#   DB        the LMDB database to build and use (default: a temporary directory)
#   LIMIT     the prover time limit in seconds (default: 60)
#   JOBS      tests run at the same time (default: 4)
#   BACKENDS  the backends to run (default: "embedded subprocess portfolio"):
#             embedded, subprocess (Sigma-rs's default: Vampire --mode vampire),
#             portfolio (subprocess with --vampire-portfolio: Vampire's CASC portfolio)
#   LOGDIR    if set, each run's output is written to LOGDIR/TEST.BACKEND.log
#   TQFILES   if 1, run each test against a knowledge base of exactly the files
#             its (file F) meta-predicates name: a check that those files are
#             enough for the test's answer
#
# Each run gets its own copy of the database: a run killed for ignoring its
# time limit leaves its LMDB reader slot taken, and after about 126 such runs
# every later one fails with MDB_READERS_FULL.
#
# The workarounds, all explained in wordproblems-report.md.  The Merge.kif fixes
# are in current SUMO; they are applied only to an older Merge.kif.
# * The knowledge base is built from a copy of Merge.kif in which the axiom
#     (=> (or (before ?POINT1 ?POINT2) (equal ?POINT1 ?POINT2)) (beforeOrEqual ?POINT1 ?POINT2))
#   has its TimePoint guards written out.  Sigma-rs 2.4.1 does not add them to
#   this axiom, so every object becomes a TimePoint and any problem that
#   selects the axiom is refuted by its axioms alone.
#   The axiom that gives (TimeIntervalFn ?POINT1 ?POINT2) its BeginFn and EndFn
#   also gets the condition (before ?POINT1 ?POINT2).  TimeIntervalFn is total,
#   so without it (TimeIntervalFn ?P ?P) is an interval that begins and ends at
#   ?P, contradicting (before (BeginFn ?I) (EndFn ?I)).
#   The axioms that make a later year, month or day of the same month earlier
#   (a gap between them) are limited to ones that are not consecutive:
#   Merge.kif also says consecutive ones meet, and an interval cannot both meet
#   and be earlier than another, so any problem with two consecutive days
#   was refuted by its axioms alone.
#   A fix the Merge.kif already has is skipped.
# * SIGMA_PINNED_OWNERSHIP_DISABLE=1, without which Sigma-rs's SInE leaves out
#   the clock-arithmetic rules (minuteOfDayDecomposition, hourBeginsAtMinute).
set -u
out=${1:?usage: run_wordproblems.sh OUT.csv [TEST.kif.tq ...]}
shift
here=$(cd "$(dirname "$0")/.." && pwd)
SUMO=${SUMO:-sumo}
KBDIR=${KBDIR:-$HOME/.sigmakee/KBs}
LIMIT=${LIMIT:-60}
JOBS=${JOBS:-4}
BACKENDS=${BACKENDS:-"embedded subprocess portfolio"}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
DB=${DB:-$work/wordproblems.lmdb}

python3 - "$KBDIR/Merge.kif" "$work/Merge.kif" <<'EOF'
import sys
text = open(sys.argv[1]).read()
old = """(=>
  (or
    (before ?POINT1 ?POINT2)
    (equal ?POINT1 ?POINT2))
  (beforeOrEqual ?POINT1 ?POINT2))"""
new = """(=>
  (and
    (instance ?POINT1 TimePoint)
    (instance ?POINT2 TimePoint)
    (or
      (before ?POINT1 ?POINT2)
      (equal ?POINT1 ?POINT2)))
  (beforeOrEqual ?POINT1 ?POINT2))"""
old2 = """    (instance ?INTERVAL TimeInterval)
    (equal
      (TimeIntervalFn ?POINT1 ?POINT2) ?INTERVAL))
  (and
    (equal
      (BeginFn ?INTERVAL) ?POINT1)"""
new2 = """    (instance ?INTERVAL TimeInterval)
    (before ?POINT1 ?POINT2)
    (equal
      (TimeIntervalFn ?POINT1 ?POINT2) ?INTERVAL))
  (and
    (equal
      (BeginFn ?INTERVAL) ?POINT1)"""
# Consecutive years, months and days meet (meetsTemporally), so only those
# further apart are earlier, which in SUMO requires a gap between them.
year_old = """      (YearFn ?N2))
    (greaterThan ?N2 ?N1))
  (earlier ?Y1 ?Y2))"""
year_new = """      (YearFn ?N2))
    (greaterThan ?N2 (AdditionFn ?N1 1)))
  (earlier ?Y1 ?Y2))"""
month_old = """    (successorClass ?N1 ?N2))
  (earlier ?M1 ?M2))"""
month_new = """    (successorClass ?N1 ?N2))
  (meetsTemporally ?M1 ?M2))"""
day_old = """          (YearFn ?Y))))
    (greaterThan ?N2 ?N1))
  (earlier ?D1 ?D2))"""
day_new = """          (YearFn ?Y))))
    (greaterThan ?N2 (AdditionFn ?N1 1)))
  (earlier ?D1 ?D2))"""
for a, b, what in ((old, new, "beforeOrEqual"), (old2, new2, "TimeIntervalFn"),
                   (year_old, year_new, "YearFn earlier"), (month_old, month_new, "MonthFn earlier"),
                   (day_old, day_new, "DayFn earlier")):
    if text.count(a) == 1:
        text = text.replace(a, b)
    elif " ".join(b.split()) not in " ".join(text.split()):
        sys.exit("run_wordproblems.sh: the %s axiom was not found in Merge.kif" % what)
open(sys.argv[2], "w").write(text)
EOF
[ -f "$work/Merge.kif" ] || exit 1

resolve() {
  case "$1" in
    Merge.kif) echo "$work/Merge.kif" ;;
    background.kif) echo "$here/tests/wordproblems/background.kif" ;;
    temporal-*.kif) echo "$here/$1" ;;
    *) echo "$KBDIR/$1" ;;
  esac
}
files_of() { grep -oE '^\(file [^)]+\)' "$1" | sed 's/^(file //; s/)$//'; }
load() {
  local db=$1; shift
  local args=()
  for x in "$@"; do args+=(-f "$(resolve "$x")"); done
  "$SUMO" -q --db "$db" load "${args[@]}" </dev/null >/dev/null 2>&1 \
    || { echo "run_wordproblems.sh: loading $* failed" >&2; exit 1; }
}
loaded=" Merge.kif Mid-level-ontology.kif Media.kif FinancialOntology.kif TransportDetail.kif"
loaded+=" temporal-structural.kif temporal-core.kif temporal-accelerators.kif"
loaded+=" temporal-anchors.kif background.kif "

if [ $# -eq 0 ]; then
  set -- "$here"/tests/wordproblems/WP*.kif.tq "$here"/tests/wordproblems/core/WP*_core.kif.tq \
    "$here"/tests/wordproblems/assisted/WP*_assisted.kif.tq
fi

# Each test names the files it needs with (file F); check they are all loaded.
bad=0
for f in "$@"; do
  for x in $(files_of "$f"); do
    case "$loaded" in
      *" $x "*) ;;
      *) echo "run_wordproblems.sh: $f: (file $x) is not loaded" >&2; bad=1 ;;
    esac
  done
done
[ $bad = 0 ] || exit 1

: > "$work/dbmap"
if [ "${TQFILES:-0}" = 1 ]; then
  for f in "$@"; do
    key=$(files_of "$f" | tr '\n' ' ')
    db="$work/tq-$(printf "%s" "$key" | md5sum | cut -c1-12).lmdb"
    [ -d "$db" ] || load "$db" $key
    printf "%s %s\n" "$f" "$db" >> "$work/dbmap"
  done
else
  [ -d "$DB" ] || load "$DB" $loaded
  for f in "$@"; do printf "%s %s\n" "$f" "$DB" >> "$work/dbmap"; done
fi

export SUMO LIMIT LOGDIR SIGMA_PINNED_OWNERSHIP_DISABLE=1 SIGMA_VAMPIRE="${VAMPIRE:-vampire}"
echo "test,kind,backend,status,seconds" > "$out"
while read -r f kbdb; do for b in $BACKENDS; do echo "$b $f $kbdb"; done; done < "$work/dbmap" |
  xargs -P "$JOBS" -L 1 bash -c '
  b=$0 f=$1 kbdb=$2
  n=$(basename "$f" .kif.tq); case "$n" in *_core) kind=core ;; *_assisted) kind=assisted ;; *) kind=full ;; esac
  db=$(mktemp -d); cp "$kbdb/data.mdb" "$db/"
  s=$(date +%s.%N)
  case "$b" in
    portfolio) opts="--backend subprocess --vampire-portfolio" ;;
    *) opts="--backend $b" ;;
  esac
  r=$(timeout -k 10 $((LIMIT + 30)) "$SUMO" -q --db "$db" test $opts --lang tff --timeout "$LIMIT" "$f" </dev/null 2>&1)
  rc=$?
  e=$(date +%s.%N)
  rm -rf "$db"
  [ -n "${LOGDIR:-}" ] && printf "%s\n" "$r" > "$LOGDIR/$n.$b.log"
  st=$(printf "%s\n" "$r" | grep -oE "SZS status [A-Za-z]+" | head -1 | cut -d" " -f3)
  [ $rc -eq 124 ] && st=Hang
  printf "%s,%s,%s,%s,%.1f\n" "${n%%_*}" "$kind" "$b" "${st:-Error}" "$(echo "$e - $s" | bc)"' >> "$out"
{ head -n 1 "$out"; tail -n +2 "$out" | sort; } > "$work/sorted.csv" && cp "$work/sorted.csv" "$out"
