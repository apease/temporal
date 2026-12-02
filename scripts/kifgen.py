"""Small helpers used while authoring the KIF files (pretty-printing long
arithmetic terms).  FloorFn is wrapped only where an Integer is required
(first argument of RemainderFn, Integer-typed relation arguments); on
integer arguments FloorFn is the identity and translates to TPTP $floor."""
import re
def F(x): return f"(FloorFn {x})"
def add(a,b): return f"(AdditionFn {a} {b})"
def sub(a,b): return f"(SubtractionFn {a} {b})"
def mul(a,b): return f"(MultiplicationFn {a} {b})"
def rem(a,n): return f"(RemainderFn {a} {n})"

def zeller(ZY, ZM, D):
    a = F(mul(13, add(ZM, 1)))
    K = rem(ZY, 100)
    s = add(D, add(mul(3, sub(a, rem(a, 5))),
          add(K, add(mul(2, sub(K, rem(K, 4))),
            add(sub(ZY, rem(ZY, 400)), mul(6, sub(ZY, K)))))))
    return rem(F(s), 7)

def pretty(s, ind=0, width=78):
    toks = re.findall(r'\(|\)|[^\s()]+', s)
    def parse(i):
        if toks[i] != '(':
            return toks[i], i + 1
        i += 1; items = []
        while toks[i] != ')':
            it, i = parse(i); items.append(it)
        return items, i + 1
    tree, _ = parse(0)
    def fmt(t, ind):
        if isinstance(t, str): return t
        flat = '(' + ' '.join(fmt(x, 0) for x in t) + ')'
        if len(flat) + ind <= width and '\n' not in flat: return flat
        out = '(' + t[0]
        args = t[1:]
        # keep short leading atoms on the head line
        while args and isinstance(args[0], str) and len(out) + len(args[0]) + ind < width - 20:
            out += ' ' + args[0]; args = args[1:]
        for x in args:
            out += '\n' + ' ' * (ind + 2) + fmt(x, ind + 2)
        return out + ')'
    return fmt(tree, ind)

if __name__ == '__main__':
    print(pretty(zeller('?ZY', '?ZM', '?D'), 4))
