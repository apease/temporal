#!/bin/bash
# vrun.sh PROBLEM SECS [extra vampire options...] -> "status seconds"
p=$1; t=$2; shift 2
s=$(date +%s.%N)
r=$(timeout $((t+10)) ${VAMPIRE:-vampire} "$@" -t $t $p 2>&1 | grep -oE "SZS status [A-Za-z]+" | head -1 | cut -d' ' -f3)
e=$(date +%s.%N); printf "%s %.2f\n" "${r:-none}" $(echo "$e - $s" | bc)
