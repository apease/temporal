#!/bin/bash
# run_wrapper.sh PROBDIR OUTFILE SECS : run vampire-temporal on every .p (2 in parallel)
dir=$1; out=$2; secs=$3; : > $out
W=$(dirname $0)/vampire-temporal
ls $dir/*.p | xargs -P 2 -I{} bash -c 'n=$(basename {} .p); s=$(date +%s.%N); r=$(timeout '"$((secs+15))"' '"$W"' -t '"$secs"' {} 2>&1 | grep -oE "SZS status [A-Za-z]+" | tail -1 | cut -d" " -f3); e=$(date +%s.%N); printf "%s %s %.1f\n" $n ${r:-none} $(echo "$e - $s" | bc)' >> $out
