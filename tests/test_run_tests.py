"""Proves each rule of tools/run-tests on throwaway fixture suites.
Run: tools/run-tests (this file is part of the root tests/ suite)."""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "run-tests")
HAVE_PYTEST = subprocess.run([sys.executable, "-c", "import pytest"], capture_output=True).returncode == 0

GOOD_UT = """
import unittest
class T(unittest.TestCase):
    def test_a(self): self.assertTrue(True)
    def test_b(self): self.assertEqual(1, 1)
"""
GOOD_PY = """
def test_a(): assert True
def test_b(): assert 1 == 1
"""


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def write(self, rel, body=""):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(textwrap.dedent(body))

    def run_tool(self, *extra, allow=()):
        cmd = [sys.executable, TOOL, "--root", self.root, "--timeout", "120"]
        for a in allow:
            cmd += ["--allow-no-tests", a]
        # an explicit empty allowlist is not expressible, so default fixtures allow a name nobody uses
        if not allow:
            cmd += ["--allow-no-tests", "nobody"]
        p = subprocess.run(cmd + list(extra), capture_output=True, text=True, timeout=300)
        return p.returncode, p.stdout + p.stderr

    def line(self, out, name):
        return [l for l in out.splitlines() if l.startswith(name + " ")][0]

    def good_root(self):
        self.write("tests/test_ok.py", GOOD_UT)


class Rules(Fixture):
    def test_good_suite_passes(self):
        self.good_root()
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)
        self.assertIn("collected=2", out)
        self.assertIn("passed=2", out)

    def test_failing_test_fails(self):
        self.write("tests/test_bad.py", GOOD_UT.replace("assertEqual(1, 1)", "assertEqual(1, 2)"))
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("failed=1", out)

    def test_zero_tests_fails(self):
        self.write("tests/test_empty.py", "import unittest\nclass T(unittest.TestCase):\n    pass\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("collected 0 tests", out)

    def test_all_skipped_fails(self):
        self.write("tests/test_skip.py", """
            import unittest
            @unittest.skip("nope")
            class T(unittest.TestCase):
                def test_a(self): pass
                def test_b(self): pass
            """)
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("every test skipped", out)
        self.assertIn("skipped=2", out)

    def test_some_skipped_still_passes(self):
        self.write("tests/test_skip.py", """
            import unittest
            class T(unittest.TestCase):
                @unittest.skip("nope")
                def test_a(self): pass
                def test_b(self): pass
            """)
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)

    def test_import_error_fails(self):
        self.write("tests/test_broken.py", "import unittest\nthis is not python\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("cannot import", out)

    def test_missing_package_named(self):
        self.write("tests/test_needs.py", "import unittest\nimport zz_no_such_pkg_xyz\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("needs package zz_no_such_pkg_xyz", out)

    def test_missing_requirements_entry_named(self):
        self.good_root()
        self.write("recipes/r/test_x.py", GOOD_UT)
        self.write("recipes/r/requirements.txt", "zz-no-such-dist-xyz>=1\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("needs package zz-no-such-dist-xyz", out)

    def test_no_tests_recipe_not_allowed_fails(self):
        self.good_root()
        self.write("recipes/newrecipe/README.md", "x\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("newrecipe", self.line(out, "newrecipe"))
        self.assertIn("NO TESTS", self.line(out, "newrecipe"))
        self.assertIn("FAIL", self.line(out, "newrecipe"))

    def test_no_tests_recipe_allowlisted_is_named_counted_and_not_a_pass(self):
        self.good_root()
        self.write("recipes/git-as-bus/README.md", "x\n")
        code, out = self.run_tool(allow=["git-as-bus"])
        self.assertEqual(code, 0, out)
        self.assertIn("NO TESTS", self.line(out, "git-as-bus"))
        self.assertNotIn("passed", self.line(out, "git-as-bus"))
        self.assertIn("2 suites found: 1 run, 1 NO TESTS", out)
        self.assertIn("NO TESTS is not a pass: git-as-bus", out)

    def test_default_allowlist_is_empty(self):
        self.write("tests/test_a.py", GOOD_UT)
        self.write("recipes/git-as-bus/README.md", "x\n")
        p = subprocess.run([sys.executable, TOOL, "--root", self.root], capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 1)
        self.assertIn("not on the no-tests list", self.line(p.stdout, "git-as-bus"))

    # Suites that once read as a pass with nothing real run (found by attacking the first version).
    def refuse(self, *files):
        self.write("tests/test_a.py", GOOD_UT)
        for n, body in enumerate(files):
            self.write("recipes/x/test_%d.py" % n, body)
        code, out = self.run_tool()
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL", self.line(out, "x"))

    def test_class_skipped_in_setupclass(self):
        self.refuse("import unittest\nclass T(unittest.TestCase):\n    @classmethod\n    def setUpClass(cls): raise unittest.SkipTest('x')\n"
                    "    def test_a(self): pass\n    def test_b(self): pass\n")

    def test_empty_file_beside_a_good_one(self):
        self.refuse("import unittest\n", GOOD_UT)

    def test_hidden_pytest_test_beside_unittest(self):
        self.refuse("if True:\n    def test_a(): assert False\n", GOOD_UT)

    def test_only_expected_failures(self):
        self.refuse("import unittest\nclass T(unittest.TestCase):\n    @unittest.expectedFailure\n    def test_a(self): assert False\n")

    @unittest.skipUnless(HAVE_PYTEST, "needs pytest")
    def test_empty_pytest_file_beside_a_good_one(self):
        self.refuse("import os\n", GOOD_PY)

    @unittest.skipUnless(HAVE_PYTEST, "needs pytest")
    def test_skipped_pytest_file_beside_a_good_one(self):
        self.refuse("import pytest\npytest.skip('x', allow_module_level=True)\n", GOOD_PY)

    @unittest.skipUnless(HAVE_PYTEST, "needs pytest")
    def test_outside_options_cannot_deselect(self):
        self.write("tests/test_a.py", GOOD_UT)
        self.write("recipes/x/test_0.py", "def test_a(): assert False\ndef test_b(): pass\n")
        env = dict(os.environ, PYTEST_ADDOPTS="-k test_b")
        p = subprocess.run([sys.executable, TOOL, "--root", self.root], capture_output=True, text=True, timeout=300, env=env)
        self.assertEqual(p.returncode, 1, p.stdout)

    def test_root_tests_folder_without_tests_fails(self):
        self.write("recipes/r/test_x.py", GOOD_UT)
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("NO TESTS", self.line(out, "tests"))

    def test_unittest_style_picks_unittest(self):
        self.good_root()
        code, out = self.run_tool()
        self.assertIn("unittest", self.line(out, "tests"))

    def test_nested_test_file_in_recipe_is_found(self):
        self.good_root()
        self.write("recipes/deep/sub/test_nested.py", GOOD_UT)
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)
        self.assertIn("collected=2", self.line(out, "deep"))

    def test_each_suite_runs_in_its_own_process(self):
        # a module-level global set in one suite must not be visible in the next
        self.write("tests/test_a.py", "import builtins, unittest\nbuiltins.LEAK = 1\n"
                   "class T(unittest.TestCase):\n    def test_a(self): pass\n")
        self.write("recipes/r/test_b.py", "import builtins, unittest\n"
                   "class T(unittest.TestCase):\n    def test_b(self): self.assertFalse(hasattr(builtins, 'LEAK'))\n")
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)


class PytestStyle(Fixture):
    def test_pytest_style_file_is_the_unittest_trap(self):
        """The original accident: unittest sees nothing in a pytest-style file and says OK."""
        self.write("tests/test_style.py", GOOD_PY)
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", os.path.join(self.root, "tests")],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("Ran 0 tests", p.stderr)
        self.assertIn("OK", p.stderr)
        # run-tests must refuse to treat that as a pass: it picks pytest and counts 2 tests,
        # or, with no pytest installed, fails and says so.
        code, out = self.run_tool()
        line = self.line(out, "tests")
        self.assertIn("pytest", line)
        if HAVE_PYTEST:
            self.assertEqual(code, 0, out)
            self.assertIn("collected=2", line)
        else:
            self.assertNotEqual(code, 0, out)
            self.assertIn("needs runner pytest", line)

    @unittest.skipUnless(HAVE_PYTEST, "pytest not installed")
    def test_pytest_failure_fails(self):
        self.write("tests/test_style.py", GOOD_PY.replace("1 == 1", "1 == 2"))
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("failed=1", out)

    @unittest.skipUnless(HAVE_PYTEST, "pytest not installed")
    def test_pytest_import_of_missing_package_named(self):
        self.write("tests/test_style.py", "import zz_no_such_pkg_xyz\ndef test_a(): pass\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("zz_no_such_pkg_xyz", out)

    @unittest.skipUnless(HAVE_PYTEST, "pytest not installed")
    def test_pytest_all_skipped_fails(self):
        self.write("tests/test_style.py", "import pytest\n@pytest.mark.skip\ndef test_a(): pass\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("every test skipped", out)

    @unittest.skipUnless(HAVE_PYTEST, "pytest not installed")
    def test_pytest_zero_collected_fails(self):
        self.write("tests/test_style.py", "import pytest\nclass TestNothing:\n    pass\n")
        code, out = self.run_tool()
        self.assertNotEqual(code, 0, out)
        self.assertIn("collected 0 tests", out)

    def test_missing_pytest_is_reported_not_skipped(self):
        """Hide pytest from the child by shadowing it with a path that makes find_spec fail."""
        self.write("tests/test_style.py", GOOD_PY)
        shim = tempfile.mkdtemp(dir=self.root)
        with open(os.path.join(shim, "sitecustomize.py"), "w") as fh:
            fh.write("import sys\nsys.modules['pytest'] = None\n")
        env = dict(os.environ, PYTHONPATH=shim)
        p = subprocess.run([sys.executable, TOOL, "--root", self.root, "--allow-no-tests", "nobody"],
                           capture_output=True, text=True, env=env, timeout=300)
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn("needs runner pytest", p.stdout)


if __name__ == "__main__":
    unittest.main()
