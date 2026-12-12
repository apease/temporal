# Sigma-rs TFF translation fixes: before and after

Dec 10, 2026

Four SUO-KIF inputs show what the branch `fix/temporal-validation-bugs` (commits bdbe987 and 5cb9415) corrects in sigma-rs's TFF output. Each section gives the KIF, the TFF from the previous build (7fb9035, the base of the branch) and the TFF from the fixed build. Both builds ran `sumo translate --lang tff` (or `sumo ask -k` for the query) against the same knowledge base: SUMO plus the temporal theory. The TFF is shown as [TPTP4X](https://github.com/TPTPWorld/TPTP4X) (`tptp4X -f tptp`) pretty-prints it. Each bare axiom is wrapped in a named `tff(...)` statement so that tptp4X will read it, and tptp4X merges consecutive quantifiers into one variable list. Where a line would pass 80 columns, a function's arguments are split at its commas and lined up under its first argument.

## A universally quantified query

The previous build turned a query's top-level `forall` into `exists`, so Vampire "proved" this false query (Thanksgiving 2034 is November 23) by choosing a day that falsifies the antecedent. The fixed build keeps `forall`, and the query is no longer proved.

KIF query:

```
(forall (?T ?Y)
  (=>
    (and
      (instance ?T USThanksgivingDay)
      (during ?T ?Y)
      (instance ?Y
        (YearFn 2034)))
    (instance ?T
      (DayFn 22
        (MonthFn November
          (YearFn 2034))))))
```

Previous build (result: Proved):

```
tff(query_0,conjecture,
    ? [X1: $i,X0: $i] :
      ( ( s__instance(X0,s__USThanksgivingDay)
        & s__during(X0,X1)
        & s__instance(X1,s__YearFn__1InFn(2034)) )
     => s__instance(X0,
                    s__DayFn__1InFn(22,
                                    s__MonthFn(s__November,
                                               s__YearFn__1InFn(2034)))) ) ).
```

Fixed build (result: Timeout):

```
tff(query_0,conjecture,
    ! [X0: $i,X1: $i] :
      ( ( s__instance(X0,s__USThanksgivingDay)
        & s__during(X0,X1)
        & s__instance(X1,s__YearFn__1InFn(2034)) )
     => s__instance(X0,
                    s__DayFn__1InFn(22,
                                    s__MonthFn(s__November,
                                               s__YearFn__1InFn(2034)))) ) ).
```

## RemainderFn

SUMO defines `RemainderFn` with the sign of the divisor, which is TPTP's `$remainder_f`; the previous build used `$remainder_t`, which takes the sign of the dividend. For -165 and 60, `$remainder_t` gives -45, so this Merge.kif axiom contradicted any clock fact with a negative amount. The fixed build uses `$remainder_f`. It also types `FloorFn` as `$int`, as its declared range `Integer` requires, so the sum stays integer instead of being cast to `$real`.

KIF axiom (Merge.kif):

```
(=>
  (and
    (instance ?NUMBER1 Integer)
    (instance ?NUMBER2 Integer)
    (equal
      (RemainderFn ?NUMBER1 ?NUMBER2) ?NUMBER)
    (not
      (equal ?NUMBER2 0)))
  (equal
    (AdditionFn
      (MultiplicationFn
        (FloorFn
          (DivisionFn ?NUMBER1 ?NUMBER2)) ?NUMBER2) ?NUMBER) ?NUMBER1))
```

Previous build:

```
tff(remainder_previous,axiom,
    ! [X2: $int,X1: $int,X0: $int] :
      ( ( s__instance__0InPred(X2,s__RealNumber)
        & s__instance__0InPred(X0,s__Integer)
        & s__instance__0InPred(X1,s__Integer)
        & ( $remainder_t(X0,X1) = X2 )
        & ( ( ~ X1 ) = 0 ) )
     => ( $sum($product($floor($quotient($to_real(X0),$to_real(X1))),
                        $to_real(X1)),
               $to_real(X2)) = $to_real(X0) ) ) ).
```

Fixed build:

```
tff(remainder_fixed,axiom,
    ! [X2: $int,X1: $int,X0: $int] :
      ( ( s__instance__0InPred(X2,s__RealNumber)
        & s__instance__0InPred(X0,s__Integer)
        & s__instance__0InPred(X1,s__Integer)
        & ( $remainder_f(X0,X1) = X2 )
        & ( X1 != 0 ) )
     => ( $sum($product($to_int($floor($quotient($to_real(X0),$to_real(X1)))),
                        X1),
               X2) = X0 ) ) ).
```

The embedded Vampire library has no `$remainder_f`, so for that backend the fixed build writes `a - b * $to_int($quotient($to_rat(a), $to_rat(b)))` instead.

The previous build writes the divisor test as `~X1 = 0`, which tptp4X reads as `( ~ X1 ) = 0`, a negated term compared with 0, not as "X1 is not 0". The fixed build (commit 5cb9415) writes `X1 != 0`.

## FloorFn of a real-valued measure

The previous build typed `(FloorFn ?N)` of a real as `$real`, so the axiom used `s__dayOffset__1RePred`, a real-valued copy of `dayOffset` that no other axiom uses. The fixed build wraps the floor in `$to_int` and uses `s__dayOffset__1InPred`, the integer form the temporal rules use. `CeilingFn` and `RoundFn` are treated the same way.

KIF axiom:

```
(=>
  (duration ?I
    (MeasureFn ?N DayDuration))
  (dayOffset ?I
    (FloorFn ?N) ?I))
```

Previous build:

```
tff(floor_previous,axiom,
    ! [X1: $real,X0: $i] :
      ( ( s__instance(X0,s__Day)
        & s__instance__0RePred(X1,s__RealNumber)
        & s__duration(X0,s__MeasureFn__1ReFn(X1,s__DayDuration)) )
     => s__dayOffset__1RePred(X0,$floor(X1),X0) ) ).
```

Fixed build:

```
tff(floor_fixed,axiom,
    ! [X1: $real,X0: $i] :
      ( ( s__instance(X0,s__Day)
        & s__instance__0RePred(X1,s__RealNumber)
        & s__duration(X0,s__MeasureFn__1ReFn(X1,s__DayDuration)) )
     => s__dayOffset__1InPred(X0,$to_int($floor(X1)),X0) ) ).
```

## holdsDuring (no first-order translation)

A formula used as an argument has no TFF form, and that has not changed. The previous build dropped it without a word, and as a query ran Vampire with no conjecture until the time limit. The fixed build says why and rejects the query at once.

KIF:

```
(holdsDuring Today
  (age Ruth
    (MeasureFn 36 YearDuration)))
```

Previous build: `translate` prints nothing; `ask` reports Timeout after 10 s.

Fixed build: `translate` prints nothing but warns, and `ask` reports Input Error:

```
WARN the formula has no Tff translation; a formula used as an argument (as in
  holdsDuring) needs --lang thf
```
