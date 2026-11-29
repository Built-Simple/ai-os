import contextlib, io, json, os, subprocess, sys, tempfile, threading, unittest
from datetime import timedelta
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handoff


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, "handoffs", "ledger.jsonl")
        os.environ["HANDOFF_LEDGER"] = self.path

    def cli(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            handoff.main(list(args))
        return buf.getvalue().strip()

    def open1(self, ask="do x", to="worker"):
        return self.cli("open", "--from", "lead", "--to", to, "--ask", ask, "--source", "docs/a.md")

    def st(self, i):
        return handoff.states(handoff.read_events())[i]

    def test_open_id_shape_and_counter(self):
        a, b = self.open1(), self.open1()
        self.assertRegex(a, r"^H-\d{8}-001-[0-9a-f]{3}$")
        self.assertRegex(b, r"^H-\d{8}-002-[0-9a-f]{3}$")

    def test_lifecycle_is_append_only(self):
        i = self.open1()
        self.cli("ack", i, "--by", "worker")
        self.assertEqual(self.st(i)["status"], "acked")
        self.cli("block", i, "--on", "owner login")
        self.assertEqual((self.st(i)["status"], self.st(i)["blocked_on"]), ("blocked", "owner login"))
        self.cli("ack", i, "--by", "worker")  # unblocked by a fresh ack
        self.assertEqual(self.st(i)["status"], "acked")
        self.cli("done", i, "--by", "worker", "--result", "PR merged")
        self.assertEqual((self.st(i)["status"], self.st(i)["result"]), ("done", "PR merged"))
        self.cli("block", i, "--on", "late")  # done is terminal
        self.assertEqual(self.st(i)["status"], "done")
        self.assertEqual(len(handoff.read_events()), 6)

    def test_unknown_id_rejected_and_nothing_written(self):
        self.open1()
        with self.assertRaises(SystemExit):
            self.cli("done", "H-19990101-001-abc", "--by", "x", "--result", "y")
        self.assertEqual(len(handoff.read_events()), 1)

    def test_list_filters_and_stale(self):
        a = self.open1("one", to="alice"); b = self.open1("two", to="bob")
        self.cli("done", b, "--by", "bob", "--result", "ok")
        out = self.cli("list", "--open")
        self.assertIn(a, out); self.assertNotIn(b, out); self.assertNotIn("STALE", out)
        self.assertIn(b, self.cli("list", "--to", "bob"))
        self.assertNotIn(a, self.cli("list", "--to", "bob"))
        self.assertIn("STALE", self.cli("list", "--open", "--stale-hours", "0"))
        later = handoff.now() + timedelta(hours=25)
        self.assertTrue(handoff.is_stale(self.st(a), 24, later))
        self.assertFalse(handoff.is_stale(self.st(b), 24, later))

    def test_due_and_overdue(self):
        i = self.cli("open", "--from", "a", "--to", "b", "--ask", "x", "--due", "90")
        d = handoff.parse(self.st(i)["due"]) - handoff.now()
        self.assertTrue(timedelta(minutes=89) < d < timedelta(minutes=91))
        self.assertFalse(handoff.is_overdue(self.st(i)))
        self.assertTrue(handoff.is_overdue(self.st(i), handoff.now() + timedelta(hours=2)))
        j = self.cli("open", "--from", "a", "--to", "b", "--ask", "x", "--due", "2020-01-01T00:00:00Z")
        self.assertIn("OVERDUE", self.cli("list", "--open"))
        self.cli("done", j, "--by", "b", "--result", "ok")
        self.assertFalse(handoff.is_overdue(self.st(j)))
        with self.assertRaises(SystemExit):
            self.cli("open", "--from", "a", "--to", "b", "--ask", "x", "--due", "soon")

    def test_summary(self):
        a, b, c, d = (self.open1() for _ in range(4))
        self.cli("ack", b, "--by", "w"); self.cli("block", c, "--on", "x"); self.cli("done", d, "--by", "w", "--result", "ok")
        s = handoff.summary_counts()
        self.assertEqual((s["total"], s["open"], s["unacked"], s["acked"], s["blocked"], s["done"]), (4, 3, 1, 1, 1, 1))
        self.assertIn("open=3", self.cli("summary"))

    def test_verify_catches_merge_damage(self):
        i = self.open1()
        self.assertEqual(self.cli("verify"), "ok")
        with open(self.path) as f:
            line = f.readline()
        with open(self.path, "a") as f:  # what merge=union can produce if two clones reused an id
            f.write(line)
            f.write(json.dumps({"event": "ack", "id": "H-1-x", "by": "w", "ts": "2026-01-01T00:00:00+00:00"}) + "\n")
        with self.assertRaises(SystemExit) as cm:
            self.cli("verify")
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(len(handoff.problems(handoff.read_events())), 2)
        self.assertEqual(self.st(i)["status"], "open")  # duplicate open does not reset state

    def test_conflict_markers_give_clear_error(self):
        self.open1()
        with open(self.path, "a") as f:
            f.write("<<<<<<< HEAD\n")
        with self.assertRaises(SystemExit) as cm:
            handoff.read_events()
        self.assertIn("not JSON", str(cm.exception))

    def test_default_path_is_repo_relative(self):
        del os.environ["HANDOFF_LEDGER"]
        repo = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", repo], check=True)
        old = os.getcwd()
        os.makedirs(os.path.join(repo, "sub"))
        os.chdir(os.path.join(repo, "sub"))
        try:
            self.assertEqual(os.path.realpath(handoff.ledger_path()),
                             os.path.realpath(os.path.join(repo, "handoffs", "ledger.jsonl")))
        finally:
            os.chdir(old)

    def test_concurrent_threads_and_processes(self):
        ids = []
        def w():
            ids.append(handoff.open_handoff(NS(frm="a", to="b", ask="x", source=None)))
        ts = [threading.Thread(target=w) for _ in range(30)]
        [t.start() for t in ts]; [t.join() for t in ts]
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "handoff.py")
        ps = [subprocess.Popen([sys.executable, script, "open", "--from", "a", "--to", "b", "--ask", "x"],
                               stdout=subprocess.PIPE) for _ in range(10)]
        ids += [p.communicate()[0].decode().strip() for p in ps]
        self.assertEqual(len(set(ids)), 40)
        self.assertEqual(len(handoff.read_events()), 40)  # no torn lines
        self.assertEqual(handoff.problems(handoff.read_events()), [])


if __name__ == "__main__":
    unittest.main()
