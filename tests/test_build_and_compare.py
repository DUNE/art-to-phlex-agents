"""build_and_compare.sh must not build without permission, and must notice differences."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPT = os.path.join(KIT, "skills", "art-phlex-validate", "scripts", "build_and_compare.sh")
GUARD = os.path.join(KIT, "hooks", "guard.py")


def git(top, *args):
    subprocess.run(["git", "-C", top, "-c", "user.name=t", "-c", "user.email=t@example.org",
                    *args], check=True, capture_output=True)


class BuildAndCompare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(os.path.realpath(tmp.name), "builds")
        self.area = os.path.join(self.root, "M")
        self.worktree = os.path.join(os.path.realpath(tmp.name), "pkg")
        os.makedirs(self.worktree)
        with open(os.path.join(self.worktree, "CMakeLists.txt"), "w") as fh:
            fh.write("project(mypkg VERSION 1.0 LANGUAGES CXX)\n")
        git(self.worktree, "init", "-q")
        git(self.worktree, "add", ".")
        git(self.worktree, "commit", "-q", "-m", "base")

    def run_script(self, *args, **env):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("ART_PHLEX_")}
        clean.update(ART_PHLEX_BUILD_ROOT=self.root, **env)
        return subprocess.run(["bash", SCRIPT, *args], env=clean, capture_output=True, text=True)

    def init(self):
        r = self.run_script("-C", self.area, "init", self.worktree, "HEAD", "M", "v1", "e28:prof")
        self.assertEqual(r.returncode, 0, r.stderr)

    def job(self, out, config, log, status=0):
        d = os.path.join(self.area, out, config)
        os.makedirs(d, exist_ok=True)
        for name, text in (("job.log", log), ("exit_status", f"{status}\n")):
            with open(os.path.join(d, name), "w") as fh:
                fh.write(text)
        open(os.path.join(self.area, "fcl", config + ".fcl"), "w").close()

    def test_building_is_off_by_default(self):
        self.init()
        for cmd in (["setup"], ["build", "base"], ["test"], ["run", "base", "x"],
                    ["control", "x"], ["all"]):
            r = self.run_script("-C", self.area, *cmd)
            self.assertEqual(r.returncode, 1, cmd)
            self.assertIn("building is off", r.stderr, cmd)

    def test_settings_file_cannot_allow_building(self):
        self.init()
        with open(os.path.join(self.area, "validate.env"), "a") as fh:
            fh.write("ART_PHLEX_ALLOW_BUILD=1\n")
        self.assertIn("building is off", self.run_script("-C", self.area, "all").stderr)

    def test_area_must_be_under_the_root(self):
        r = self.run_script("-C", self.worktree, "sync")
        self.assertEqual(r.returncode, 1)
        self.assertIn("is not under", r.stderr)

    def test_init_reads_the_package_and_keeps_an_existing_area(self):
        self.init()
        with open(os.path.join(self.area, "validate.env")) as fh:
            self.assertIn("PACKAGE=mypkg\n", fh.read())
        r = self.run_script("-C", self.area, "init", self.worktree, "HEAD", "M", "v1", "q")
        self.assertIn("already exists", r.stderr)

    def test_logs_ignore_timing_but_not_content(self):
        self.init()
        memory = "  Peak virtual memory usage (VmPeak)  : %s MB\n"
        self.job("a", "run_x", "made 5 hits\n" + memory % "1.0")
        self.job("b", "run_x", "made 5 hits\n" + memory % "2.0")
        self.job("c", "run_x", "made 6 hits\n" + memory % "1.0")
        self.assertEqual(self.run_script("-C", self.area, "logs", "a", "b").returncode, 0)
        self.assertEqual(self.run_script("-C", self.area, "logs", "a", "c").returncode, 1)
        self.assertEqual(self.run_script("-C", self.area, "logs", "a", "missing").returncode, 1)

    def test_products_need_a_field_for_every_branch(self):
        self.init()
        settings = os.path.join(self.area, "validate.env")
        with open(settings) as fh:
            text = fh.read().replace("COMPARE=\n", "COMPARE=products\n")
        refused = "only the number of objects"
        for flatten, bad in (("--branch 'a=X.'", True), ("--branch=a=X. --field=a:e=o.e()", False),
                             ("--branch 'a=X.' --field 'a:e=o.e()' --branch 'b=Y.'", True),
                             ("--branch 'a=X.' --field 'a:e=o.e()'", False)):
            with open(settings, "w") as fh:
                fh.write(text.replace("FLATTEN=()", f"FLATTEN=({flatten})"))
            # An apptainer that does nothing: only the settings check is under test.
            r = self.run_script("-C", self.area, "compare", "x", "y", APPTAINER="/bin/true")
            self.assertEqual(refused in r.stderr, bad, flatten + r.stderr)

    def test_errors_compare_status_and_message(self):
        self.init()
        self.job("a", "fail_x", "cet::exception: bad label\n", 1)
        self.job("b", "fail_x", "cet::exception: bad label\n", 1)
        self.job("c", "fail_x", "cet::exception: bad label\n", 9)
        self.job("d", "fail_x", "cet::exception: bad size\n", 1)
        for other, status in (("b", 0), ("c", 1), ("d", 1)):
            r = self.run_script("-C", self.area, "errors", "a", other)
            self.assertEqual(r.returncode, status, other)


class Guard(unittest.TestCase):
    def decision(self, command):
        event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": "/"}
        out = subprocess.run([sys.executable, GUARD], input=json.dumps(event), text=True,
                             env={**os.environ, "ART_PHLEX_GUARD": "1"},
                             capture_output=True).stdout
        return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else None

    def test_agents_cannot_allow_building(self):
        for command in ("ART_PHLEX_ALLOW_BUILD=1 kit/build_and_compare.sh -C a all",
                        "export ART_PHLEX_ALLOW_BUILD=1", "env ART_PHLEX_ALLOW_BUILD=1 x"):
            self.assertEqual(self.decision(command), "deny", command)

    def test_container_shell_asks(self):
        self.assertEqual(self.decision("/kit/sl7_shell.sh mrb b"), "ask")
        self.assertEqual(self.decision("bash /kit/sl7_shell.sh"), "ask")

    def test_the_build_script_and_reading_are_not_blocked(self):
        self.assertIsNone(self.decision("/kit/build_and_compare.sh -C a all"))
        self.assertIsNone(self.decision("grep -n ART_PHLEX_ALLOW_BUILD README.md"))


if __name__ == "__main__":
    unittest.main()
