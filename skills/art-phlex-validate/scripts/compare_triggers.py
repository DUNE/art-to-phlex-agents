#!/usr/bin/env python3
"""Compare every filter decision (art::TriggerResults) of two sets of jobs, event by event.

  compare_triggers.py DIR_A DIR_B CONFIG...

Reads DIR/CONFIG/art.root. Needs PyROOT, so run it where `lar` runs.
Exit status: 0 all identical, 3 something differs, 1 could not compare or nothing compared.
"""
import sys
import ROOT
ROOT.gErrorIgnoreLevel = 6000


def read(path):
    f = ROOT.TFile.Open(path)
    t = f.Get("Events")
    b = [x.GetName() for x in t.GetListOfBranches() if x.GetName().startswith("art::TriggerResults_")]
    assert len(b) == 1, "expected one TriggerResults branch in %s, found %s" % (path, b)
    out = {}
    for i in range(t.GetEntries()):
        t.GetEntry(i)
        a, w = t.EventAuxiliary, getattr(t, b[0]).product()
        out[a.run(), a.subRun(), a.event()] = [(w.wasrun(k), w.accept(k), w.error(k)) for k in range(w.size())]
    return out


if len(sys.argv) < 4:
    sys.exit(__doc__)
A, B = sys.argv[1:3]
total = bad = 0
for j in sys.argv[3:]:
    a, b = read(f"{A}/{j}/art.root"), read(f"{B}/{j}/art.root")
    if a.keys() != b.keys() or any(len(a[e]) != len(b[e]) for e in a):
        print(f"{j}: DIFFERENT events or paths")
        bad += 1
        continue
    n = sum(map(len, a.values()))
    where = {k for e in a for k in range(len(a[e])) if a[e][k] != b[e][k]}
    d = sum(x != y for e in a for x, y in zip(a[e], b[e]))
    npath = len(next(iter(a.values()))) if a else 0
    both = sum(len({a[e][k][1] for e in a}) == 2 for k in range(npath))
    total += n
    bad += d
    print(f"{j}: {len(a)} events, {n} decisions, {both} of {npath} paths give both answers -> "
          + (f"DIFFERENT ({d} decisions, {len(where)} paths)" if d else "IDENTICAL"))
print(f"total: {total} decisions, {bad} different")
sys.exit(3 if bad else 1 if total == 0 else 0)
