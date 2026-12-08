#!/bin/bash
# mine_only.sh IN.p OUT.p : keep type decls, conjecture and axioms mentioning theory symbols
pat='regorian|zeller|dayOfWeek|weekdayOffset|WeekdayOf|DayOfMonthNumber|minuteOfDay|clockTime|dateTime|threshold|leapDays|hourBegins'
(grep ", type," $1; grep -v ", type," $1 | grep -E "$pat|conjecture" | grep -v "s__instance(s__\|s__domain\|documentation\|termFormat\|s__format\|relatedInternal") > $2
