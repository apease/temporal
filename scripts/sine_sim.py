#!/usr/bin/env python3
"""Approximate simulation of SInE axiom selection over SUO-KIF files, used to
check that every axiom of the temporal theory is reachable from typical
queries at low tolerance.  Usage:
    sine_sim.py --kif Merge.kif ... --query '(daysInGregorianMonth 2 2024 29)' [--tol 1.0]
"""
import re, sys, argparse, collections
OPS = {'and','or','not','=>','<=>','exists','forall','equal'}
EXCLUDED_HEADS = {'documentation','termFormat','format','comment','externalImage'}
PINNED = {'instance':1,'subclass':1,'subrelation':1,'subAttribute':1,
          'domain':1,'domainSubclass':1,'range':1,'rangeSubclass':1,
          # facts of relations declared transitive are pinned too
          'relatedInternalConcept':1,'part':1,'successorClass':1}

def tokenize(text):
    toks = re.findall(r'"(?:[^"\\]|\\.)*"|;[^\n]*|\(|\)|[^\s()";]+', text)
    return [t for t in toks if not t.startswith(';')]

def parse_all(text):
    toks = tokenize(text); i = 0; out = []
    def p():
        nonlocal i
        t = toks[i]; i += 1
        if t == '(':
            l = []
            while toks[i] != ')':
                l.append(p())
            i += 1
            return l
        return t
    while i < len(toks):
        out.append(p())
    return out

def syms(f, acc):
    if isinstance(f, list):
        for x in f: syms(x, acc)
    else:
        if f.startswith('?') or f.startswith('@') or f.startswith('"') or f in OPS: return
        if re.fullmatch(r'-?\d+(\.\d+)?', f): return
        acc.add(f)
    return acc

def load(files):
    axioms = []
    for fn in files:
        for f in parse_all(open(fn, encoding='utf-8', errors='replace').read()):
            if isinstance(f, list) and f and isinstance(f[0], str) and f[0] in EXCLUDED_HEADS:
                continue
            axioms.append((fn, f, syms(f, set())))
    return axioms

def select(axioms, seed, tol, depth=None):
    occ = collections.Counter()
    for _, _, s in axioms:
        for x in s: occ[x] += 1
    trig = collections.defaultdict(list)
    for idx, (_, f, s) in enumerate(axioms):
        head = f[0] if isinstance(f, list) and f and isinstance(f[0], str) else None
        if head in PINNED and isinstance(f[1], str):
            trig[f[1]].append(idx); continue
        if not s: continue
        m = min(occ[x] for x in s)
        for x in s:
            if occ[x] <= tol * m:
                trig[x].append(idx)
    active = set(seed); frontier = list(seed); chosen = set(); d = 0
    while frontier and (depth is None or d < depth):
        nxt = []
        for x in frontier:
            for idx in trig.get(x, []):
                if idx not in chosen:
                    chosen.add(idx)
                    for y in axioms[idx][2]:
                        if y not in active:
                            active.add(y); nxt.append(y)
        frontier = nxt; d += 1
    return chosen, occ

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--kif', nargs='+', required=True)
    ap.add_argument('--mine', nargs='+', default=[])
    ap.add_argument('--query', required=True)
    ap.add_argument('--tol', type=float, default=1.0)
    ap.add_argument('--depth', type=int, default=None)
    ap.add_argument('--verbose', action='store_true')
    a = ap.parse_args()
    axioms = load(a.kif + a.mine)
    seed = syms(parse_all(a.query)[0], set())
    chosen, occ = select(axioms, seed, a.tol, a.depth)
    mine = [i for i,(fn,_,_) in enumerate(axioms) if fn in a.mine]
    got = [i for i in mine if i in chosen]
    print(f"selected {len(chosen)} axioms; theory axioms selected {len(got)}/{len(mine)}")
    if a.verbose:
        for i in mine:
            if i not in chosen:
                fn, f, s = axioms[i]
                m = min(occ[x] for x in s)
                trig = sorted(x for x in s if occ[x] <= a.tol * m)
                print('  MISSING', fn.split('/')[-1], 'triggers=', trig, str(f)[:110])
