#!/usr/bin/env python3
"""Inverse of defloor.py: substitute (FloorFn X) back for variables ?Vk bound
by (equal ?Vk X) in an antecedent."""
import re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from kifgen import pretty
from defloor import tok, parse, unparse
def transform(form):
    if form[0] != '=>' or not isinstance(form[1], list) or form[1][0] != 'and': return form, False
    binds = {}; keep = []
    for c in form[1][1:]:
        if isinstance(c, list) and c[0] == 'equal' and isinstance(c[1], str) and re.fullmatch(r'\?V\d+', c[1]):
            binds[c[1]] = c[2]
        else: keep.append(c)
    if not binds: return form, False
    def sub(t):
        if isinstance(t, str): return ['FloorFn', sub(binds[t])] if t in binds else t
        return [sub(x) for x in t]
    ante = keep[0] if len(keep) == 1 else ['and'] + keep
    return ['=>', sub(ante), sub(form[2])], True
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
            if re.search(r'\?V\d+', src):
                form, _ = parse(tok(src)); new, ch = transform(form)
                if ch: src = pretty(unparse(new), 0); n += 1
            out.append(src); i = j + 1; continue
        out.append(text[i]); i += 1
    return ''.join(out), n
for fn in sys.argv[1:]:
    new, n = process(open(fn).read()); open(fn, 'w').write(new); print(f'{fn}: restored {n} forms')
