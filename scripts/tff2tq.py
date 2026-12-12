#!/usr/bin/env python3
"""Convert the TFF0 conjectures of pstanica/temporal_vampire into Sigma-rs
test queries (.kif.tq) over the SUMO vocabulary of this theory.

    tff2tq.py CONJECTURES.tff OUTDIR [--prefix P] [--time 60]

Vocabulary mapping (original -> SUMO):
  ymd(Y,M,D)                      (DayFn D (MonthFn <month class> (YearFn Y)))
  dt(Y,M,D,H,Min)                 (MinuteFn Min (HourFn H <date>))
  monday ... sunday               Monday ... Sunday
  calc_date(I,M,Y,R)              (gregorianDayIndexDate I M Y R)
  weekday(Dt,W)                   (dayOfWeek Dt W)
  nth_weekday_date(N,W,M,Y,R)     (nthWeekdayOfMonth N W (MonthFn <M> (YearFn Y)) R)
  last_weekday_date(W,M,Y,R)      (lastWeekdayOfMonth W (MonthFn <M> (YearFn Y)) R)
  calc_datetime(Y,M,D,H,Mi,AD,AH,AM,R)
                                  (dateTimeAddition (MinuteFn Mi (HourFn H <date>)) AD AH AM R)
  normalize_time(SH,SM,AH,AM,EH,EM,DD)
                                  (clockTimeAddition (MinuteFn SM (HourFn SH Day)) AH AM
                                                     (MinuteFn EM (HourFn EH Day)) DD)
  is_days_in_month(M,Y,L)         (daysInGregorianMonth M Y L)
  is_days_in_year(Y,L)            (daysInGregorianYear Y L)
  is_leap_year(Y)                 (instance Y GregorianLeapYearNumber)
  valid_date(Y,M,D)               (validGregorianDate Y M D)
  valid_day(D)                    (instance D DayOfMonthNumber)
  calc_nth_offset(S,T,O)          (weekdayOffset S T O)
  map_iso(I,W) / map_name_to_int  zellerWeekdayCode / weekdayZellerCode
  year_span_days / leap_days_before  gregorianYearSpanDays / leapDaysBefore
  $sum $difference $product       AdditionFn SubtractionFn MultiplicationFn
  $less $lesseq $greater $greatereq  lessThan lessThanOrEqualTo greaterThan greaterThanOrEqualTo
A month variable that occurs only as the month of a date (and in equations
with numerals) becomes a month-class variable; one that is also used
arithmetically keeps its number and is tied to a month-class variable by
(gregorianMonthNumber ?MONTH ?M) inside its quantifier.
"""
import re, sys, os, argparse

# The files every converted conjecture needs: SUMO's upper and mid-level
# ontologies and the four theory files, written as TQ (file F) meta-predicates.
THEORY_FILES = ['Merge.kif', 'Mid-level-ontology.kif', 'temporal-structural.kif',
                'temporal-core.kif', 'temporal-accelerators.kif', 'temporal-anchors.kif']

MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
          'August', 'September', 'October', 'November', 'December']
DAYS = {d: d.capitalize() for d in
        ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']}

# ------------------------------------------------------------------ parsing
TOK = re.compile(r'\s*(<=>|=>|!=|\$?[A-Za-z_][A-Za-z0-9_]*|-?\d+|[()\[\],:&|~=!?])')

def tokenize(s):
    s = s.strip(); out = []; i = 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m:
            raise ValueError('cannot tokenize at: ' + s[i:i + 30])
        out.append(m.group(1)); i = m.end()
    return out

class P:
    def __init__(self, toks): self.t = toks; self.i = 0
    def peek(self): return self.t[self.i] if self.i < len(self.t) else None
    def eat(self, x=None):
        tok = self.t[self.i]
        if x is not None and tok != x:
            raise ValueError(f'expected {x} got {tok}')
        self.i += 1; return tok
    def formula(self):           # <=>, => lowest
        left = self.disj()
        if self.peek() in ('=>', '<=>'):
            op = self.eat(); right = self.formula()
            return (op, left, right)
        return left
    def disj(self):
        parts = [self.conj()]
        while self.peek() == '|':
            self.eat(); parts.append(self.conj())
        return parts[0] if len(parts) == 1 else ('or', *parts)
    def conj(self):
        parts = [self.unary()]
        while self.peek() == '&':
            self.eat(); parts.append(self.unary())
        return parts[0] if len(parts) == 1 else ('and', *parts)
    def unary(self):
        t = self.peek()
        if t == '~':
            self.eat(); return ('not', self.unary())
        if t in ('?', '!'):
            self.eat(); self.eat('[')
            vs = []
            while True:
                v = self.eat(); self.eat(':'); ty = self.eat()
                vs.append((v, ty))
                if self.peek() == ',': self.eat(); continue
                break
            self.eat(']'); self.eat(':')
            body = self.unary()
            return ('exists' if t == '?' else 'forall', vs, body)
        if t == '(':
            self.eat(); f = self.formula(); self.eat(')'); return f
        a = self.term()
        if self.peek() in ('=', '!='):
            op = self.eat(); b = self.term()
            return ('=', a, b) if op == '=' else ('not', ('=', a, b))
        return ('atom', a)
    def term(self):
        t = self.eat()
        if self.peek() == '(':
            self.eat(); args = [self.term()]
            while self.peek() == ',':
                self.eat(); args.append(self.term())
            self.eat(')')
            return (t, *args)
        return t

def parse_conjectures(text):
    text = re.sub(r'%[^\n]*', '', text)
    out = []
    for m in re.finditer(r'tff\(\s*(\w+)\s*,\s*conjecture\s*,(.*?)\)\.\s*(?=tff\(|\Z)', text, re.S):
        name, body = m.group(1), m.group(2)
        p = P(tokenize(body)); f = p.formula()
        assert p.i == len(p.t), (name, p.t[p.i:])
        out.append((name, ' '.join(body.split()), f))
    return out

# ---------------------------------------------------------------- analysis
def walk_terms(f, fn):
    """Apply fn to every term (tuple or str) occurring in formula f."""
    if f[0] in ('and', 'or'):
        for g in f[1:]: walk_terms(g, fn)
    elif f[0] in ('=>', '<=>'):
        walk_terms(f[1], fn); walk_terms(f[2], fn)
    elif f[0] == 'not': walk_terms(f[1], fn)
    elif f[0] in ('exists', 'forall'): walk_terms(f[2], fn)
    elif f[0] == '=': walk_term(f[1], fn); walk_term(f[2], fn)
    elif f[0] == 'atom': walk_term(f[1], fn)

def walk_term(t, fn):
    fn(t)
    if isinstance(t, tuple):
        for a in t[1:]: walk_term(a, fn)

def month_positions(f):
    """Variables used as the month of a date / month argument."""
    pos = set()
    def visit(t):
        if isinstance(t, tuple):
            h = t[0]
            if h in ('ymd',) and isinstance(t[2], str): pos.add(t[2])
            if h == 'dt' and isinstance(t[2], str): pos.add(t[2])
    walk_terms(f, visit)
    return pos

def numeric_uses(f, var):
    """Does var occur somewhere other than a date month slot or `var = numeral`?"""
    found = [False]
    def scan_formula(g):
        k = g[0]
        if k in ('and', 'or'):
            for h in g[1:]: scan_formula(h)
        elif k in ('=>', '<=>'): scan_formula(g[1]); scan_formula(g[2])
        elif k == 'not': scan_formula(g[1])
        elif k in ('exists', 'forall'): scan_formula(g[2])
        elif k == '=':
            a, b = g[1], g[2]
            if (a == var and isinstance(b, str) and re.fullmatch(r'-?\d+', b)) or \
               (b == var and isinstance(a, str) and re.fullmatch(r'-?\d+', a)):
                return
            scan_term(a); scan_term(b)
        elif k == 'atom': scan_term(g[1])
    def scan_term(t, in_date=False):
        if t == var and not in_date: found[0] = True
        if isinstance(t, tuple):
            if t[0] in ('ymd', 'dt'):
                for i, a in enumerate(t[1:], 1):
                    scan_term(a, in_date=(i == 2))
            else:
                for a in t[1:]: scan_term(a)
    scan_formula(f)
    return found[0]

# ---------------------------------------------------------------- emitting
class Emit:
    def __init__(self, f):
        self.class_vars = {}     # month var -> class var name
        self.linked = {}         # numeric month var -> class var (needs gregorianMonthNumber)
        for v in month_positions(f):
            if numeric_uses(f, v):
                self.linked[v] = v + 'MONTH'
            else:
                self.class_vars[v] = v
    def month(self, t):
        if isinstance(t, str) and re.fullmatch(r'\d+', t): return MONTHS[int(t) - 1]
        if t in self.class_vars: return '?' + self.class_vars[t]
        if t in self.linked: return '?' + self.linked[t]
        raise ValueError('month term ' + str(t))
    def date(self, y, m, d):
        return f'(DayFn {self.term(d)} (MonthFn {self.month(m)} (YearFn {self.term(y)})))'
    def term(self, t, intpos=False):
        if isinstance(t, str):
            if re.fullmatch(r'-?\d+', t): return t
            if t in DAYS: return DAYS[t]
            if re.fullmatch(r'[A-Z][A-Za-z0-9_]*', t): return '?' + t
            raise ValueError('constant ' + t)
        h, args = t[0], t[1:]
        if h in ('$sum', '$difference', '$product'):
            fn = {'$sum': 'AdditionFn', '$difference': 'SubtractionFn', '$product': 'MultiplicationFn'}[h]
            s = f'({fn} {self.term(args[0])} {self.term(args[1])})'
            return f'(FloorFn {s})' if intpos else s
        if h == 'ymd': return self.date(*args)
        if h == 'dt':
            y, m, d, hh, mi = args
            return f'(MinuteFn {self.term(mi)} (HourFn {self.term(hh)} {self.date(y, m, d)}))'
        raise ValueError('function ' + h)
    def I(self, t): return self.term(t, intpos=True)
    def atom(self, a):
        h, x = a[0], a[1:]
        if h == 'calc_date':
            return f'(gregorianDayIndexDate {self.I(x[0])} {self.I(x[1])} {self.I(x[2])} {self.term(x[3])})'
        if h == 'weekday':
            return f'(dayOfWeek {self.term(x[0])} {self.term(x[1])})'
        if h == 'nth_weekday_date':
            return (f'(nthWeekdayOfMonth {self.I(x[0])} {self.term(x[1])} '
                    f'(MonthFn {self.month(x[2])} (YearFn {self.I(x[3])})) {self.term(x[4])})')
        if h == 'last_weekday_date':
            return (f'(lastWeekdayOfMonth {self.term(x[0])} '
                    f'(MonthFn {self.month(x[1])} (YearFn {self.I(x[2])})) {self.term(x[3])})')
        if h == 'calc_datetime':
            y, m, d, hh, mi, ad, ah, am, r = x
            start = f'(MinuteFn {self.I(mi)} (HourFn {self.I(hh)} {self.date(y, m, d)}))'
            return f'(dateTimeAddition {start} {self.I(ad)} {self.I(ah)} {self.I(am)} {self.term(r)})'
        if h == 'normalize_time':
            sh, sm, ah, am, eh, em, dd = x
            return (f'(clockTimeAddition (MinuteFn {self.I(sm)} (HourFn {self.I(sh)} Day)) '
                    f'{self.I(ah)} {self.I(am)} (MinuteFn {self.I(em)} (HourFn {self.I(eh)} Day)) {self.I(dd)})')
        simple = {'is_days_in_month': 'daysInGregorianMonth', 'is_days_in_year': 'daysInGregorianYear',
                  'valid_date': 'validGregorianDate', 'calc_nth_offset': 'weekdayOffset',
                  'map_iso': 'zellerWeekdayCode', 'map_name_to_int': 'weekdayZellerCode',
                  'year_span_days': 'gregorianYearSpanDays', 'leap_days_before': 'leapDaysBefore'}
        if h in simple:
            return f'({simple[h]} ' + ' '.join(self.I(a) for a in x) + ')'
        if h == 'is_leap_year': return f'(instance {self.I(x[0])} GregorianLeapYearNumber)'
        if h == 'valid_day': return f'(instance {self.I(x[0])} DayOfMonthNumber)'
        cmp = {'$less': 'lessThan', '$lesseq': 'lessThanOrEqualTo',
               '$greater': 'greaterThan', '$greatereq': 'greaterThanOrEqualTo'}
        if h in cmp: return f'({cmp[h]} {self.term(x[0])} {self.term(x[1])})'
        raise ValueError('predicate ' + h)
    def formula(self, f):
        k = f[0]
        if k in ('and', 'or'):
            return f'({k} ' + ' '.join(self.formula(g) for g in f[1:]) + ')'
        if k == '=>': return f'(=> {self.formula(f[1])} {self.formula(f[2])})'
        if k == '<=>': return f'(<=> {self.formula(f[1])} {self.formula(f[2])})'
        if k == 'not': return f'(not {self.formula(f[1])})'
        if k == '=':
            a, b = f[1], f[2]
            if a in self.class_vars and isinstance(b, str) and re.fullmatch(r'\d+', b):
                return f'(equal ?{self.class_vars[a]} {MONTHS[int(b) - 1]})'
            if b in self.class_vars and isinstance(a, str) and re.fullmatch(r'\d+', a):
                return f'(equal ?{self.class_vars[b]} {MONTHS[int(a) - 1]})'
            return f'(equal {self.term(a)} {self.term(b)})'
        if k == 'atom': return self.atom(f[1])
        if k in ('exists', 'forall'):
            names = []; links = []
            for v, ty in f[1]:
                if v in self.class_vars: names.append('?' + self.class_vars[v])
                elif v in self.linked:
                    names += ['?' + v, '?' + self.linked[v]]
                    links.append(f'(gregorianMonthNumber ?{self.linked[v]} ?{v})')
                else: names.append('?' + v)
            body = self.formula(f[2])
            if links:
                lk = ' '.join(links)
                guard = links[0] if len(links) == 1 else f'(and {lk})'
                body = (f'(and {lk} {body})' if k == 'exists'
                        else f'(=> {guard} {body})')
            return f'({k} ({" ".join(names)}) {body})'
        raise ValueError(k)

def pretty(s, width=78):
    toks = re.findall(r'\(|\)|[^\s()]+', s)
    def parse(i):
        if toks[i] != '(': return toks[i], i + 1
        i += 1; items = []
        while toks[i] != ')':
            it, i = parse(i); items.append(it)
        return items, i + 1
    tree, _ = parse(0)
    def fmt(t, ind):
        if isinstance(t, str): return t
        flat = '(' + ' '.join(fmt(x, 0) for x in t) + ')'
        if len(flat) + ind <= width: return flat
        out = '(' + t[0]
        rest = t[1:]
        if t[0] in ('exists', 'forall') and rest:
            out += ' ' + fmt(rest[0], ind); rest = rest[1:]
        for x in rest: out += '\n' + ' ' * (ind + 2) + fmt(x, ind + 2)
        return out + ')'
    return fmt(tree, 0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('outdir')
    ap.add_argument('--prefix', default='')
    ap.add_argument('--time', type=int, default=60)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    n = 0
    for name, original, f in parse_conjectures(open(a.src).read()):
        kif = pretty(Emit(f).formula(f))
        path = os.path.join(a.outdir, f'{a.prefix}{name}.kif.tq')
        with open(path, 'w') as out:
            out.write(f';; Converted from pstanica/temporal_vampire {os.path.basename(a.src)}\n')
            out.write(f';; tff({name}, conjecture, {original}).\n')
            out.write(f'(note {a.prefix}{name})\n(time {a.time})\n')
            out.write(''.join(f'(file {f})\n' for f in THEORY_FILES))
            out.write('(query\n')
            out.write('\n'.join('  ' + l for l in kif.split('\n')) + ')\n(answer yes)\n')
        n += 1
    print(f'[OK] {n} tests written to {a.outdir}')

if __name__ == '__main__':
    main()
