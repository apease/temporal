#!/bin/bash
# run_probs.sh PROBDIR OUTFILE SECS [MODE] : run Vampire on every .p (2 in parallel)
dir=$1; out=$2; secs=$3; mode=${4:-casc}; : > $out
ls $dir/*.p | xargs -P 2 -I{} bash -c 'n=$(basename {} .p); s=$(date +%s.%N); r=$(timeout '"$((secs+10))"' '"${VAMPIRE:-vampire}"' --mode '"$mode"' -t '"$secs"' {} 2>&1 | grep -oE "SZS status [A-Za-z]+" | tail -1 | cut -d" " -f3); e=$(date +%s.%N); printf "%s %s %.1f\n" $n ${r:-none} $(echo "$e - $s" | bc)' >> $out
