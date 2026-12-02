#!/usr/bin/env python3
"""Rewrite every (FloorFn X) in an implication as a fresh variable ?Vk bound by
(equal ?Vk X) in the antecedent: (=> A C[(FloorFn X)]) becomes
(=> (and A (equal ?Vk X)) C[?Vk]), which is logically equivalent.  Forms
without FloorFn, comments and layout are left untouched."""
import re, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from kifgen import pretty

def tok(s): return re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()]+', s)
def parse(toks, i=0):
    if toks[i] != '(': return toks[i], i + 1
    i += 1; out = []
    while toks[i] != ')':
        x, i = parse(toks, i); out.append(x)
    return out, i + 1
def unparse(t): return t if isinstance(t, str) else '(' + ' '.join(unparse(x) for x in t) + ')'

def transform(form, counter):
    eqs = []
    def walk(t):
        if isinstance(t, str): return t
        if t and t[0] == 'FloorFn':
            inner = walk(t[1]); counter[0] += 1; v = f'?V{counter[0]}'
            eqs.append(['equal', v, inner]); return v
        return [walk(x) for x in t]
    if form[0] != '=>': raise ValueError('FloorFn outside an implication: ' + unparse(form)[:80])
    ante, cons = walk(form[1]), walk(form[2])
    if eqs:
        ante = (ante[:] + eqs) if (isinstance(ante, list) and ante[0] == 'and') else ['and', ante] + eqs
    return ['=>', ante, cons]

def process(text):
    out = []; i = 0; n = 0
    while i < len(text):
        if text[i] == ';':
            j = text.index('\n', i) if '\n' in text[i:] else len(text); out.append(text[i:j]); i = j; continue
        if text[i] == '(':
            depth = 0; j = i; instr = False
            while True:
                c = text[j]
                if c == '"': instr = not instr
                elif not instr and c == '(': depth += 1
                elif not instr and c == ')':
                    depth -= 1
                    if depth == 0: break
                j += 1
            src = text[i:j + 1]
            if 'FloorFn' in src:
                form, _ = parse(tok(src)); counter = [0]
                src = pretty(unparse(transform(form, counter)), 0); n += 1
            out.append(src); i = j + 1; continue
        out.append(text[i]); i += 1
    return ''.join(out), n

if __name__ == '__main__':
    for fn in sys.argv[1:]:
        new, n = process(open(fn).read())
        open(fn, 'w').write(new); print(f'{fn}: rewrote {n} forms')
