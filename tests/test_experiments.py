"""Tests for the experiments and the tool that writes their pages. Run: tools/run-tests"""
import copy
import importlib.machinery
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "build-experiments")
_l = importlib.machinery.SourceFileLoader("build_experiments", TOOL)
B = importlib.util.module_from_spec(importlib.util.spec_from_loader("build_experiments", _l))
_l.exec_module(B)


class Experiments(unittest.TestCase):
    def run_in(self, change, *args):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(t + "/tools")
            shutil.copy(TOOL, t + "/tools/")
            shutil.copytree(os.path.join(ROOT, "experiments"), t + "/experiments")
            if change:
                change(t + "/experiments/")
            p = subprocess.run([sys.executable, "-B", t + "/tools/build-experiments"] + list(args), capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

    def edit(self, f, a, b):
        def change(d):
            with open(d + f, encoding="utf-8") as fh:
                s = fh.read()
            self.assertIn(a, s)
            with open(d + f, "w", encoding="utf-8") as fh:
                fh.write(s.replace(a, b, 1))
        return change

    def test_the_rows_are_whole_and_the_pages_are_what_they_say(self):
        self.assertEqual(B.problems(B.load()), [])
        rc, o = self.run_in(None, "--check")
        self.assertEqual((rc, o), (0, "%d experiments, pages up to date\n" % len(B.load())))

    def test_the_number_on_the_page_is_the_number_of_experiments(self):
        with open(os.path.join(ROOT, "experiments", "README.md"), encoding="utf-8") as fh:
            t = fh.read()
        n = len(B.load())
        self.assertEqual(re.findall(r"\b([0-9][0-9,]*) experiments?\b", t), [str(n)])
        self.assertEqual(sum(int(x) for x in re.findall(r"\.md\) \| ([0-9]+) \|", t)), n)
        counts = re.findall(r"\.md\) \| ([0-9]+) \| ([0-9]+) \| ([0-9]+) \| ([0-9]+) \|", t)
        for c in counts:
            self.assertEqual(int(c[0]), sum(map(int, c[1:])))
        heads = 0
        for g in B.GROUPS:
            p = os.path.join(ROOT, "experiments", B.slug(g))
            if os.path.exists(p):
                with open(p, encoding="utf-8") as fh:
                    heads += len(re.findall(r"^## ", fh.read(), re.M))
        self.assertEqual(heads, n)
        for word in ("thousand", "3,000", "3000", "hundreds"):
            self.assertNotIn(word, t)
        line = "%d experiments. Each is something we really tried, "
        self.assertEqual(t.split("\n")[2][:len(line % n)], line % n)      # the counted number, and no promise of more

    def test_a_row_with_something_missing_or_wrong_is_refused(self):
        good = B.load()[0]
        self.assertEqual(B.problems([good]), [])
        for f in B.FIELDS:
            for bad in (None, "", " ", " x", "x ", "a\nb", 5, "caf" + chr(233)):
                r = dict(good, **{f: bad})
                self.assertTrue(B.problems([r]), (f, bad))
            r = copy.deepcopy(good)
            del r[f]
            self.assertTrue(B.problems([r]), f)
        for extra in ({"source": "x"}, {"n": "1"}, {"group": "Other"}, {"outcome": "great"}, {"date": "2026"}, {"date": "2026-13"}, {"date": "2026-11-05"}, {"date": "1999-01"}):
            self.assertTrue(B.problems([dict(good, **extra)]), extra)
        self.assertTrue(B.problems([good, dict(good, what="other words")]))
        self.assertTrue(B.problems([good, dict(good, job=good["job"].upper())]))

    def test_check_sees_a_page_changed_missing_or_left_over_and_changes_nothing(self):
        f = B.slug(B.GROUPS[0])
        for change in (self.edit("README.md", "really tried", "really liked"), self.edit(f, "**", "***"), lambda d: os.unlink(d + f), lambda d: shutil.copy(d + f, d + "old.md"),
                       self.edit("experiments.json", '"cost": "', '"cost": "now ')):
            rc, o = self.run_in(change, "--check")
            self.assertEqual(rc, 1, o)
            self.assertIn("not what the data says", o)

    def test_bad_data_writes_nothing(self):
        for change in (self.edit("experiments.json", '"outcome": "', '"outcome": "x'), self.edit("experiments.json", '"job"', '"jobs"')):
            for args in ((), ("--check",)):
                rc, o = self.run_in(change, *args)
                self.assertEqual(rc, 1, o)
                self.assertIn("1: ", o)
                self.assertNotIn("Traceback", o)

        def empty(d):
            with open(d + "experiments.json", "w") as fh:
                fh.write("[]")
        self.assertEqual(self.run_in(empty)[0], 1)


if __name__ == "__main__":
    unittest.main()
