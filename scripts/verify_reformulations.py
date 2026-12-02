#!/usr/bin/env python3
"""Exhaustively checks the division-free arithmetic used in the SUO-KIF theory
against direct proleptic-Gregorian computation (Python's datetime/calendar and
Euclidean // and %).  Every identity below is used verbatim in temporal-*.kif."""
import calendar, datetime

def rem(x, n):            # SUMO RemainderFn as translated by Sigma-rs: TPTP $remainder_t
    r = abs(x) % abs(n)
    return r if x >= 0 else -r

def leap(y): return y > 0 and y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)

# --- 1. Zeller's congruence, original (pstanica) form ----------------------
def zeller_orig(y, m, d):
    if m <= 2: zy, zm = y - 1, m + 12
    else: zy, zm = y, m
    K, J = zy % 100, zy // 100
    t2 = d + (13 * (zm + 1)) // 5 + K + K // 4 + J // 4 - 2 * J
    return t2 % 7

# --- 1b. division-free form used in the KIF (all dividends >= 0) ------------
def zeller_kif(y, m, d):
    if m <= 2: zy, zm = y - 1, m + 12
    else: zy, zm = y, m
    K = rem(zy, 100)
    a = 13 * (zm + 1)
    s = (d + 3 * (a - rem(a, 5)) + K + 2 * (K - rem(K, 4))
           + (zy - rem(zy, 400)) + 6 * (zy - K))
    assert s >= 0
    return rem(s, 7)

ZCODE = {0: 5, 1: 6, 2: 0, 3: 1, 4: 2, 5: 3, 6: 4}   # Zeller code -> Python weekday()
n = 0
for y in range(1, 10000):
    for m in range(1, 13):
        for d in range(1, calendar.monthrange(y, m)[1] + 1):
            h1, h2 = zeller_orig(y, m, d), zeller_kif(y, m, d)
            assert h1 == h2, (y, m, d, h1, h2)
            assert ZCODE[h1] == datetime.date(y, m, d).weekday(), (y, m, d)
            n += 1
print(f"[OK] Zeller division-free form == original == datetime for {n} dates (years 1-9999)")

# --- 2. leap_days_before, multiplied through by 400 --------------------------
def ldb(y):  x = y - 1; return x // 4 - x // 100 + x // 400
for y in range(1, 20001):
    x = y - 1
    lhs = 400 * ldb(y)
    rhs = 100 * (x - rem(x, 4)) - 4 * (x - rem(x, 100)) + (x - rem(x, 400))
    assert lhs == rhs, y
    assert ldb(y) == sum(1 for k in range(1, y) if leap(k))
print("[OK] 400*leapDaysBefore identity and leap count, years 1-20000")

# --- 3. year-span closed forms (accelerator lemmas) -------------------------
def span(y, n): return 365 * n + ldb(y + n) - ldb(y)
ind = lambda c: 1 if c else 0
def case_lemmas(y):
    """The span lemmas of temporal-accelerators.kif, as written: every case
    whose condition holds, with the constant it gives."""
    r4, r100, r400 = rem(y - 1, 4), rem(y - 1, 100), rem(y - 1, 400)
    out = {1: {366 if leap(y) else 365}, 4: set(), 10: set(), 100: set(), 400: {146097}}
    if r100 <= 95: out[4].add(1461)
    if r400 >= 396: out[4].add(1461)
    if r100 >= 96 and r400 <= 395: out[4].add(1460)
    for c4, base in ((r4 <= 1, 3652), (r4 >= 2, 3653)):
        if not c4: continue
        if r100 <= 89: out[10].add(base)
        if r400 >= 390: out[10].add(base)
        if r100 >= 90 and r400 <= 389: out[10].add(base - 1)
    out[100].add(36525 if r400 >= 300 else 36524)
    return out
for y in range(1, 20001):
    for n, vals in case_lemmas(y).items():
        assert vals == {span(y, n)}, (y, n, vals)      # exhaustive and exact
    assert span(y, 4) == (datetime.date(y + 4, 1, 1) - datetime.date(y, 1, 1)).days if y + 4 < 10000 else True
print("[OK] year-span lemmas for N = 1, 4, 10, 100, 400, years 1-20000")

# --- 3b. exact span definition multiplied through by 400 ----------------------
def G(y):
    x = y - 1
    return 100 * (x - rem(x, 4)) - 4 * (x - rem(x, 100)) + (x - rem(x, 400))
for y in range(1, 3001):
    for n in list(range(1, 50)) + [100, 101, 400, 401, 999, 1000]:
        assert 400 * span(y, n) == 146000 * n + G(y + n) - G(y), (y, n)
        assert span(y, n) == sum(366 if leap(k) else 365 for k in range(y, y + n)) if n < 50 else True
print("[OK] 400*span == 146000*N + G(Y+N) - G(Y) (Y 1-3000, assorted N)")

# --- 4. time normalization (Euclidean mixed radix) -------------------------
def norm_orig(sh, sm, ah, am):
    tm = sm + am; em = tm % 60; ch = tm // 60
    th = sh + ah + ch; return th % 24, em, th // 24
def norm_kif(sh, sm, ah, am):
    t = 60 * (sh + ah) + sm + am; dd = 0
    while t >= 1440: t -= 1440; dd += 1          # recursive carry lemma (+1 day)
    while t < 0:     t += 1440; dd -= 1          # recursive carry lemma (-1 day)
    em = rem(t, 60); eh = (t - em) // 60         # hour looked up from 24 facts
    assert 0 <= eh < 24 and 60 * eh == t - em
    return eh, em, dd
cnt = 0
for sh in range(-30, 50):
    for sm in range(-70, 130, 7):
        for ah in range(-60, 80, 3):
            for am in range(-200, 300, 11):
                assert norm_orig(sh, sm, ah, am) == norm_kif(sh, sm, ah, am); cnt += 1
print(f"[OK] time-normalization lemmas agree with Euclidean definition on {cnt} cases")

# --- 5. weekday offset (calc_nth_offset) ------------------------------------
for s in range(7):
    for t in range(7):
        assert (t - s + 7) % 7 == rem(t - s + 7, 7)
print("[OK] weekday-offset remainder is Euclidean on its domain")
print("[OK] all reformulation checks passed")
