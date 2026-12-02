#!/bin/bash
# drop_test.sh BASE.p REGEX [secs] : remove non-type axioms matching REGEX, run casc
(grep ", type," $1; grep -v ", type," $1 | grep -vE "$2") > /tmp/dt.p
echo "$(timeout $(( ${3:-40}+10 )) ${VAMPIRE:-vampire} --mode ${MODE:-casc} -t ${3:-40} /tmp/dt.p 2>&1 | grep -oE 'SZS status [A-Za-z]+' | tail -1) (dropped $(grep -v ', type,' $1 | grep -cE "$2")) :: $2"
