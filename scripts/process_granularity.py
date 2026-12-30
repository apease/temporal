#!/usr/bin/env python3
"""Check scripts/process_granularity.tsv against SUMO and write process-granularity.kif.

    scripts/process_granularity.py [--kbdir ~/workspace/sumo]

The table gives, for every subclass of Process in SUMO, whether it is a
subclass of SubstanceLikeProcess (S) or of ObjectLikeProcess (O), and its
processCorpuscle (or - for none).  The constraints checked are the ones
under which the axioms for SubstanceLikeProcess, ObjectLikeProcess and
processCorpuscle in granularity.kif are consistent with the class
hierarchy:

- every corpuscle is a known Process class;
- a corpuscle is not the class itself or one of its ancestors;
- an object-like class has no descendant as its corpuscle;
- every descendant of an object-like class is object-like;
- no chain of corpuscles from the corpuscle's own corpuscle on leads back to
  the class or one of its descendants;
- a substance-like class has an object-like corpuscle: no proper part of a
  corpuscle keeps the class, which a divisible corpuscle would contradict.
"""
import argparse
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP = {"tinySUMO.kif", "tinyIntSUMO.kif"}
NEW = {  # new corpuscle classes defined in granularity.kif, and their parents
    "Uttering": ["Vocalizing"],
    "ElementaryChemicalReaction": ["ChemicalProcess"],
    "Inferring": ["Reasoning"],
    "ToolStroke": ["BodyMotion"],
    "CommunicativeAct": ["Communication"],
    "ExerciseRepetition": ["BodyMotion"],
}
IN_THEORY = {("processCorpuscle", "Walking", "Stepping"), ("ObjectLikeProcess", "Discovering", None),
             ("processCorpuscle", "Discovering", "Perception")}


def hierarchy(kbdir):
    sup = collections.defaultdict(set)
    for f in sorted(glob.glob(os.path.join(kbdir, "*.kif"))):
        if os.path.basename(f) in SKIP:
            continue
        text = open(f, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"^\(subclass\s+([A-Za-z0-9_-]+)\s+([A-Za-z0-9_-]+)\s*\)", text, re.M):
            sup[m.group(1)].add(m.group(2))
    for c, ps in NEW.items():
        sup[c].update(ps)
    return sup


def closure(sup):
    memo = {}

    def anc(c, stack=()):
        if c in memo:
            return memo[c]
        out = set()
        for p in sup.get(c, ()):
            if p not in stack:
                out.add(p)
                out |= anc(p, stack + (c,))
        memo[c] = out
        return out
    return anc


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kbdir", default=os.path.expanduser("~/workspace/sumo"))
    args = ap.parse_args()
    sup = hierarchy(args.kbdir)
    anc = closure(sup)
    rows = {}
    for line in open(os.path.join(HERE, "process_granularity.tsv")):
        if line.startswith("#") or not line.strip():
            continue
        c, kind, corp = line.rstrip("\n").split("\t")
        if c in rows:
            sys.exit(f"duplicate row {c}")
        rows[c] = (kind, None if corp == "-" else corp)
    procs = {c for c in sup if "Process" in anc(c)}
    desc = collections.defaultdict(set)
    for c in procs:
        for a in anc(c):
            desc[a].add(c)
    errors = []
    for c in sorted(procs - set(rows)):
        errors.append(f"{c}: Process subclass missing from the table")
    for c, (kind, k) in rows.items():
        if kind not in ("S", "O"):
            errors.append(f"{c}: kind {kind}")
        if c not in procs:
            errors.append(f"{c}: not a Process subclass")
        if kind == "S" and any(rows.get(a, ("S",))[0] == "O" for a in anc(c)):
            bad = [a for a in anc(c) if rows.get(a, ("S",))[0] == "O"]
            errors.append(f"{c}: substance-like under object-like {bad}")
        if k is None:
            continue
        if k not in procs:
            errors.append(f"{c}: corpuscle {k} is not a Process class")
        if k == c or k in anc(c):
            errors.append(f"{c}: corpuscle {k} is the class or an ancestor")
        if kind == "O" and k in desc[c]:
            errors.append(f"{c}: object-like with descendant corpuscle {k}")
        if kind == "S" and rows.get(k, ("O",))[0] == "S":
            errors.append(f"{c}: substance-like with substance-like corpuscle {k}")
        seen, cur = {k}, rows.get(k, (None, None))[1]
        while cur is not None and cur not in seen:
            seen.add(cur)
            if cur == c or cur in desc[c]:
                errors.append(f"{c}: corpuscle chain {k} -> ... -> {cur} returns to the class")
                break
            cur = rows.get(cur, (None, None))[1]
    if errors:
        print("\n".join(errors))
        sys.exit(f"{len(errors)} errors")
    mixed = {c for c, (k, _) in rows.items()
             if k == "S" and any(rows.get(d, ("S",))[0] == "O" for d in desc[c])}
    write_kif(rows, mixed)
    write_report(rows, sup, mixed)
    s = sum(1 for k, _ in rows.values() if k == "S")
    n = sum(1 for _, c in rows.values() if c)
    print(f"{len(rows)} classes: {s - len(mixed)} substance-like, {len(mixed)} mixed, "
          f"{len(rows) - s} object-like, {n} with a processCorpuscle, {len(rows) - n} without")


def write_report(rows, sup, mixed):
    s = sorted(c for c, (k, _) in rows.items() if k == "S" and c not in mixed)
    m = sorted(mixed)
    o = sorted(c for c, (k, _) in rows.items() if k == "O")
    corp = collections.Counter(k for _, k in rows.values() if k)
    lines = [
        "# Process granularity: a survey of SUMO's Process classes",
        "",
        "Generated by `scripts/process_granularity.py` from",
        "`scripts/process_granularity.tsv`; the KIF is `process-granularity.kif`.",
        "",
        "Every subclass of `Process` in SUMO (all files but the tiny test KBs), and",
        "the six corpuscle classes `granularity.kif` adds, is either",
        "",
        "- **substance-like** (a subclass of `SubstanceLikeProcess`): divisible down to its",
        "  `processCorpuscle`.  A subprocess containing two corpuscles keeps the",
        "  class (two steps of a walk are walking); no proper part of one corpuscle",
        "  does (half a step is not walking); or",
        "- **object-like** (a subclass of `ObjectLikeProcess`): no proper subprocess keeps the",
        "  class (part of a selecting is not a selecting); or",
        "- **mixed**: divisible, but with object-like subclasses (`Communication`",
        "  has `Stating`, `Breathing` has `Inhaling`).  Membership in",
        "  `SubstanceLikeProcess` is inherited, so such a class is a subclass of",
        "  neither, and its subclasses are classified one by one.",
        "",
        f"| | classes | with a corpuscle |",
        f"|---|---|---|",
        f"| substance-like | {len(s)} | {sum(1 for c in s if rows[c][1])} |",
        f"| mixed | {len(m)} | {sum(1 for c in m if rows[c][1])} |",
        f"| object-like | {len(o)} | {sum(1 for c in o if rows[c][1])} |",
        f"| total | {len(rows)} | {sum(1 for c in rows if rows[c][1])} |",
        "",
        "Most used corpuscles: " + ", ".join(f"`{k}` ({n})" for k, n in corp.most_common(15)) + ".",
        "",
        "A class with no corpuscle (`-`) is either continuous at SUMO's level of",
        "detail (flows, radiation, heat, weather conditions, diseases), a mixed",
        "umbrella whose subclasses carry the corpuscles (`Motion`,",
        "`IntentionalProcess`), or itself a unit (`MuscularContraction`,",
        "`NerveFiring`).",
        "",
        "| class | kind | corpuscle | superclasses |",
        "|---|---|---|---|",
    ]
    for c in sorted(rows):
        k, p = rows[c]
        kind = "mixed" if c in mixed else "substance-like" if k == "S" else "object-like"
        lines.append(f"| {c} | {kind} | "
                     f"{p or '-'} | {', '.join(sorted(sup.get(c, ())))} |")
    open(os.path.join(ROOT, "process-granularity.md"), "w").write("\n".join(lines) + "\n")


def write_kif(rows, mixed):
    out = [";; " + "=" * 76,
           ";; process-granularity.kif",
           ";;",
           ";; Generated by scripts/process_granularity.py from",
           ";; scripts/process_granularity.tsv; edit the table, not this file.",
           ";; For every subclass of Process in SUMO: whether it is a subclass of",
           ";; SubstanceLikeProcess or of ObjectLikeProcess, and its",
           ";; processCorpuscle where it has one.  Requires granularity.kif.",
           ";; " + "=" * 76, ""]
    for c in sorted(rows):
        kind, k = rows[c]
        kind_class = "SubstanceLikeProcess" if kind == "S" else "ObjectLikeProcess"
        if c not in mixed and (kind_class, c, None) not in IN_THEORY:
            out.append(f"(subclass {c} {kind_class})")
        if k and ("processCorpuscle", c, k) not in IN_THEORY:
            out.append(f"(processCorpuscle {c} {k})")
    open(os.path.join(ROOT, "process-granularity.kif"), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
