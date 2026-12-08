#!/bin/bash
# try_conj.sh BASE.p 'tff conjecture formula' [secs]
grep -v "conjecture" $1 > /tmp/tc.p; echo "tff(c, conjecture, $2)." >> /tmp/tc.p
r=$(timeout $(( ${3:-10} + 5 )) ${VAMPIRE:-vampire} --mode ${MODE:-vampire} -t ${3:-10} /tmp/tc.p 2>&1 | grep -oE "SZS status [A-Za-z]+|Time limit|Refutation not found|rror.*" | head -1); echo "${r:-none} :: $2"
