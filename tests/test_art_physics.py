"""art_physics.py compare must not say IDENTICAL about something it did not compare.

Needs PyROOT; without it every test here is skipped.
"""

import array
import os
import subprocess
import sys
import tempfile
import unittest

try:
    import ROOT
except ImportError:
    ROOT = None

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "art-phlex-extract",
                      "scripts", "art_physics.py")
NAN = float("nan")


@unittest.skipIf(ROOT is None, "needs PyROOT")
class Compare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def write(self, name, rows=3, x=1.5, big=2**60, vec=(1.0, 2.0), arr=(1.0, 2.0, 3.0), var=(1, 2),
              text="a", extra=False, empty_tree=False, hist=None, nested=False, graph=False):
        path = os.path.join(self.tmp, name)
        f = ROOT.TFile(path, "RECREATE")
        t = ROOT.TTree("t", "t")
        bx, bb = array.array("d", [x]), array.array("q", [big])
        ba, bn = array.array("f", arr), array.array("i", [len(var)])
        bv = array.array("i", list(var) + [0] * (5 - len(var)))
        v, s = ROOT.std.vector("float")(), ROOT.std.string(text)
        for value in vec:
            v.push_back(value)
        t.Branch("x", bx, "x/D")
        t.Branch("big", bb, "big/L")
        t.Branch("arr", ba, "arr[3]/F")
        t.Branch("n", bn, "n/I")
        t.Branch("var", bv, "var[n]/I")
        t.Branch("vec", v)
        t.Branch("text", s)
        if extra:
            t.Branch("extra", bx, "extra/D")
        if nested:
            vv = ROOT.std.vector("vector<float>")()
            vv.push_back(v)
            t.Branch("nested", vv)
        for _ in range(rows):
            t.Fill()
        if empty_tree:
            e = ROOT.TTree("empty", "empty")
            e.Branch("y", bx, "y/D")
        if hist is not None:
            h = ROOT.TH1D("h", "h", 10, 0, 10)
            h.Fill(hist)
        if graph:
            ROOT.TGraph(2, array.array("d", [0, 1]), array.array("d", [0, 1])).Write("g")
        f.Write()
        f.Close()
        return path

    def compare(self, a, b, *opts):
        out = os.path.join(self.tmp, "cmp")
        r = subprocess.run([sys.executable, SCRIPT, "compare", a, b, "--out", out, *opts],
                           capture_output=True, text=True)
        with open(os.path.join(out, "summary.md")) as fh:
            return r.returncode, fh.read().strip().splitlines()[-1], r.stdout + r.stderr

    def check(self, status, verdict, a, b, *opts):
        rc, last, log = self.compare(self.write("a.root", **a), self.write("b.root", **b), *opts)
        self.assertEqual(rc, status, log)
        self.assertTrue(last.startswith(verdict), last)
        return log

    def test_same_content(self):
        full = dict(hist=3)
        self.check(0, "IDENTICAL", full, full)

    def test_changes_are_found(self):
        for change in (dict(x=1.25), dict(big=2**60 + 1), dict(vec=(1.0, 2.5)), dict(vec=(1.0,)),
                       dict(arr=(1.0, 2.0, 4.0)), dict(var=(1, 3)), dict(text="b"), dict(rows=4)):
            with self.subTest(change):
                self.check(1, "DIFFERENT", {}, change)

    def test_branch_on_one_side_only(self):
        self.check(1, "DIFFERENT", {}, dict(extra=True))
        self.check(1, "DIFFERENT", dict(extra=True), {})

    def test_histograms(self):
        self.check(1, "DIFFERENT", dict(hist=3), dict(hist=4))
        self.check(1, "DIFFERENT", dict(hist=3), {})

    def test_no_rows_anywhere(self):
        self.check(1, "NOTHING COMPARED", dict(rows=0), dict(rows=0))

    def test_one_empty_tree_is_reported_but_passes(self):
        log = self.check(0, "IDENTICAL", dict(empty_tree=True), dict(empty_tree=True))
        self.assertIn("no rows in either file: empty", log)

    def test_equal_nan_is_equal(self):
        self.check(0, "IDENTICAL", dict(x=NAN), dict(x=NAN))
        self.check(1, "DIFFERENT", dict(x=NAN), {})

    def test_unreadable_content_is_not_a_pass(self):
        for opt in (dict(nested=True), dict(graph=True)):
            with self.subTest(opt):
                self.check(1, "INCOMPLETE", opt, opt)

    def test_selection(self):
        a, b = dict(nested=True), dict(nested=True, vec=(9.0,))
        self.check(0, "IDENTICAL", a, b, "--branch", "x")
        self.check(1, "DIFFERENT", a, b, "--branch", "vec")
        self.check(1, "DIFFERENT", a, b, "--branch", "x", "--branch", "typo")


if __name__ == "__main__":
    unittest.main()
