#!/bin/bash
# run_tests.sh KB OUTCSV TESTDIR... -- run every .kif.tq through `sumo test`
# (Sigma-rs SInE selection + TFF translation + Vampire via the subprocess
# backend and scripts/vampire-temporal), two tests at a time.
# Environment: SUMO (sumo executable), VAMPIRE (Vampire executable).
# KB must hold the files the tests name with (file F): Merge.kif,
# Mid-level-ontology.kif and the four temporal-*.kif theory files.
kb=$1; out=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
export SUMO=${SUMO:-sumo} VAMPIRE=${VAMPIRE:-vampire} KB=$kb HERE=$here
echo "test,dir,status,seconds" > "$out"
find "$@" -name '*.kif.tq' | sort | xargs -P 2 -I{} bash -c '
  f={}; n=$(basename $f .kif.tq); d=$(basename $(dirname $f)); s=$(date +%s.%N)
  r=$(timeout 150 $SUMO -q --kb $KB test --backend subprocess --vampire $HERE/vampire-temporal --lang tff "$f" </dev/null 2>&1 | grep -oE "SZS status [A-Za-z]+" | head -1 | cut -d" " -f3)
  e=$(date +%s.%N); printf "%s,%s,%s,%.1f\n" "$n" "$d" "${r:-Error}" $(echo "$e - $s" | bc)' >> "$out"
