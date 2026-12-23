"""art_inventory.py must read the files it was asked to read, and say so."""

import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "art-phlex-extract", "scripts")
SCRIPT = os.path.join(SCRIPTS, "art_inventory.py")

BEFORE = """
class X : public art::EDProducer {
  explicit X(fhicl::ParameterSet const& p) : fT(p.get<double>("Threshold", 5.0)) { produces<int>("a"); }
  void produce(art::Event& e) override { }
};
DEFINE_ART_MODULE(X)
"""
AFTER = BEFORE.replace('"Threshold", 5.0', '"Thresh", 6.0')
REFACTORED = BEFORE.replace("{ }", "{ run(); }")
MODULE = "pkg/X_module.cc"


def write(top, text):
    path = os.path.join(top, MODULE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


class PathResolution(unittest.TestCase):
    """A main checkout and a worktree both hold pkg/X_module.cc; the shell is in the first."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.main = os.path.join(tmp.name, "main")
        self.wt = os.path.join(tmp.name, "wt")
        write(self.main, BEFORE)
        git = ["git", "-C", self.main, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
               "-c", "commit.gpgsign=false"]
        for cmd in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "base"],
                    ["worktree", "add", "-q", self.wt]):
            subprocess.run(git + cmd, check=True, capture_output=True)
        write(self.wt, AFTER)

    def run_script(self, *args, script=SCRIPT, cwd=None):
        return subprocess.run([sys.executable, script, *args], cwd=cwd or self.main,
                              capture_output=True, text=True)

    def diff(self, *repo, after=MODULE):
        return self.run_script(*repo, "contract-diff", "--before", f"git:HEAD:{MODULE}", "--after", after)

    def test_contract_diff_reads_the_worktree(self):
        r = self.diff("--repo", self.wt)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('"Thresh" default=6.0', r.stdout)
        self.assertIn(os.path.join(self.wt, MODULE), r.stderr)

    def test_contract_reads_the_worktree(self):
        r = self.run_script("--repo", self.wt, "contract", MODULE)
        self.assertIn('"Thresh"', r.stdout)
        self.assertNotIn("reading", r.stdout)  # stdout is redirected to contract.after.txt

    def test_scan_and_report_use_the_repo(self):
        os.remove(os.path.join(self.main, MODULE))
        r = self.run_script("--repo", self.wt, "scan", "pkg")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(MODULE, r.stdout)
        self.assertEqual(self.run_script("--repo", self.wt, "report", MODULE).returncode, 0)

    def test_scan_of_a_missing_directory_fails(self):
        self.assertNotEqual(self.run_script("--repo", self.wt, "scan", "nope").returncode, 0)

    def test_file_missing_from_repo_is_an_error(self):
        os.remove(os.path.join(self.wt, MODULE))
        r = self.diff("--repo", self.wt)
        self.assertIn("not a regular file", r.stderr)
        self.assertNotIn("unchanged", r.stdout)

    def test_same_text_on_both_sides_is_not_a_pass(self):
        r = self.diff()  # no --repo: this reads the unmodified main checkout
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertNotIn("unchanged", r.stdout)

    def test_refactor_with_same_contract_passes(self):
        write(self.wt, REFACTORED)
        r = self.diff("--repo", self.wt)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("contract unchanged", r.stdout)

    def test_absolute_path_and_no_repo_still_work(self):
        self.assertEqual(self.diff(after=os.path.join(self.wt, MODULE)).returncode, 1)
        self.assertEqual(self.diff("--repo", ".", after=os.path.join(self.wt, MODULE)).returncode, 1)

    def test_check_purity_reads_the_worktree(self):
        write(self.main, "int f();\n")
        r = self.run_script("--repo", self.wt, MODULE, script=os.path.join(SCRIPTS, "check_purity.py"))
        self.assertNotEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
