#!/bin/bash
# dump_problems.sh KB OUTDIR TESTDIR... : have Sigma-rs translate every .kif.tq test
# (SInE selection + TFF translation exactly as `sumo test` does) into TPTP files.
S=${SUMO:-sumo}; kb=$1; out=$2; shift 2; mkdir -p $out
for d in "$@"; do for f in $d/*.kif.tq; do n=$(basename $f .kif.tq)
  timeout 120 $S -q --kb $kb test --backend subprocess --vampire /bin/false --lang tff -k $out/$n.p $f </dev/null >/dev/null 2>&1
done; done
ls $out | wc -l
