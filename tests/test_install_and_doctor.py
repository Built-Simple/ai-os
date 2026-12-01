"""Tests for install.sh and tools/aios-doctor, using stub gh / claude on PATH.

No network, no real sign-in, no real GitHub. Run: tools/run-tests
"""
import fcntl
import os
import pty
import re
import select
import shutil
import stat
import subprocess
import signal
import tempfile
import termios
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(ROOT, "install.sh")
DOCTOR = os.path.join(ROOT, "tools", "aios-doctor")
CORE_TOOLS = ["bash", "sh", "env", "python3", "uname", "dirname", "basename", "ls", "mkdir",
              "rmdir", "cp", "cat", "grep", "sed", "head", "cut", "rm", "true", "mv", "tr", "stty", "dd", "wc"]
DUMMY_SECRET = "dummy-secret-value-do-not-print-123"

STUB_VERSIONED = '#!/usr/bin/env bash\necho "%s 9.9.9 (stub)"\n'


with open(os.path.join(ROOT, "tests", "stubs", "gh")) as _fh:
    STUB_GH = _fh.read()


def git_init(path, bare=False):
    """git init on a branch called main, without 'git init -b' (needs git 2.28; old Mac CLT git lacks it)."""
    subprocess.run(["git", "init", "-q"] + (["--bare"] if bare else []) + [path], check=True)
    subprocess.run(["git", "-C", path, "symbolic-ref", "HEAD", "refs/heads/main"], check=True)


def write_exe(path, text):
    with open(path, "w") as fh:
        fh.write(text)
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="aios-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.core = os.path.join(self.tmp, "core")     # minimal tools only
        self.stubs = os.path.join(self.tmp, "stubs")   # gh, claude, bw ...
        os.makedirs(self.core)
        os.makedirs(self.stubs)
        for t in CORE_TOOLS:
            p = shutil.which(t)
            if p:
                os.symlink(p, os.path.join(self.core, t))
        self.log = os.path.join(self.tmp, "calls.log")
        open(self.log, "w").close()
        self.remote = os.path.join(self.tmp, "remote.git")
        git_init(self.remote, bare=True)
        self.git_dir = os.path.join(self.tmp, "gitbin")
        os.makedirs(self.git_dir)
        os.symlink(shutil.which("git"), os.path.join(self.git_dir, "git"))
        self.have_git = True
        self.env_extra = {}

    def path(self):
        parts = [self.stubs, self.core]
        if self.have_git:
            parts.insert(1, self.git_dir)
        return os.pathsep.join(parts)

    def env(self):
        e = {"PATH": self.path(), "HOME": self.home, "STUB_LOG": self.log,
             "STUB_TEMPLATE": ROOT, "STUB_REMOTE": self.remote,
             "GH_TOKEN": DUMMY_SECRET, "GIT_CONFIG_GLOBAL": os.devnull,
             "GIT_CONFIG_SYSTEM": os.devnull,
             "AIOS_EXTRA_PATH": ""}   # a real Mac's Homebrew must not leak into the tests
        e.update(self.env_extra)
        return {k: v for k, v in e.items() if v is not None}   # None = leave it unset

    def add_stub(self, name, text=None):
        write_exe(os.path.join(self.stubs, name), text or STUB_VERSIONED % name)

    def calls(self):
        with open(self.log) as fh:
            return fh.read()

    def sh(self, args, cwd=None):
        p = subprocess.run(args, cwd=cwd or self.tmp, env=self.env(), capture_output=True,
                           text=True, stdin=subprocess.DEVNULL, timeout=120, start_new_session=True)
        return p.returncode, p.stdout + p.stderr

    def sh_tty(self, args, answer="pat", first=b"", before=None, redirect=None):
        """Run with a terminal of its own, and answer the account question the way a person would."""
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.tmp)
            if redirect:
                f = os.open(redirect, os.O_WRONLY | os.O_CREAT, 0o600)
                os.dup2(f, 1)
                os.dup2(f, 2)
            os.execvpe(shutil.which(args[0]), args, self.env())
        if first:
            os.set_blocking(fd, False)
            try:
                while first:
                    first = first[os.write(fd, first):]
            except BlockingIOError:
                pass
            os.set_blocking(fd, True)
        buf, asked, end = b"", False, time.time() + 60
        while time.time() < end:
            if not select.select([fd], [], [], 0.5)[0]:
                continue
            try:
                c = os.read(fd, 65536)
            except OSError:
                break
            if not c:
                break
            buf += c
            if not asked and buf.endswith(b"anything else stops: "):
                asked = True
                if before:
                    before()
                os.write(fd, b"\x04" if answer is None else answer.encode() + b"\n")
        _, st = os.waitpid(pid, 0)
        os.close(fd)
        self.asked = asked
        return os.WEXITSTATUS(st), buf.decode("utf-8", "replace").replace("\r\n", "\n")


class InstallTests(Base):
    def install(self, *extra):
        return self.sh_tty(["bash", INSTALL, "--dir", os.path.join(self.home, "my-ai-os"), *extra])

    # ---- whose account is it? asked before anything is made
    def stopped(self, code, out):
        self.assertEqual(code, 1, out)
        self.assertNotIn("repo create", self.calls())
        self.assertFalse(os.path.exists(os.path.join(self.home, "my-ai-os")), out)

    def user(self, text):
        p = os.path.join(self.tmp, "who")
        with open(p, "w") as fh:
            fh.write(text)
        self.env_extra["STUB_GH_USER_FILE"] = p

    ARGS = property(lambda self: ["bash", INSTALL, "--dir", os.path.join(self.home, "my-ai-os")])

    def test_account_is_shown_and_only_its_exact_name_is_a_yes(self):
        self.add_stub("gh", STUB_GH)
        for bad in ("", "y", "yes", "PAT", " pat", "pat ", "patx", "other", None):
            code, out = self.sh_tty(self.ARGS, bad)
            self.assertTrue(self.asked)
            self.assertIn("signed in on this computer: pat", out)
            self.assertIn("STOPPED", out)
            self.assertIn("gh auth logout", out)
            self.stopped(code, out)
        code, out = self.sh_tty(self.ARGS, "pat")
        self.assertEqual(code, 0, out)
        self.assertIn("gh repo create pat/my-ai-os --private", self.calls())

    def test_account_no_terminal_stops_even_with_the_name_on_stdin(self):
        self.add_stub("gh", STUB_GH)
        for how in (["bash"], ["bash", "--posix"], ["dash"], ["sh"]):
            exe = shutil.which(how[0])
            if not exe:
                continue
            p = subprocess.run([exe] + how[1:] + self.ARGS[1:], cwd=self.tmp, env=self.env(), input="pat\npat\n", capture_output=True, text=True, start_new_session=True)
            self.assertIn("STOPPED. There is no terminal", p.stdout, how)
            self.assertIn("open a terminal yourself", p.stdout, how)
            self.stopped(p.returncode, p.stdout)

    def flood(self, shell, size, unit=b"pat\n", answer=b"\n", sig=None):
        """Type `size` bytes as fast as they are taken, from before the question on. Returns (code or -signal, output, asked,
        was the terminal raw at some point, is it back as it was)."""
        fd, slave = pty.openpty()          # we keep the terminal open ourselves, to see how it is left
        pid = os.fork()
        if pid == 0:
            os.setsid()
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
            for n in (0, 1, 2):
                os.dup2(slave, n)
            os.chdir(self.tmp)
            os.execve(shutil.which(shell), [shell] + self.ARGS[1:], self.env())
        flags = lambda: termios.tcgetattr(slave)[3] & (termios.ECHO | termios.ICANON)
        was, stop = flags(), threading.Event()

        def typing():
            left = b"\n\n\n" + unit * ((size or 0) // len(unit))
            while left and not stop.is_set():
                if select.select([], [fd], [], 0.05)[1]:
                    try:
                        left = left[os.write(fd, left[:1024]):] or (unit * 1024 if size is None else b"")     # None: never stops
                    except OSError:
                        return
        th = threading.Thread(target=typing, daemon=True)
        th.start()
        buf, asked, raw, sent, status, end = b"", False, False, False, None, time.time() + 25
        while time.time() < end:
            if flags() != was:
                raw = True
                if sig and not sent:
                    sent = True
                    os.write(fd, b"\x03") if sig == "Ctrl-C" else os.kill(pid, sig)
            if select.select([fd], [], [], 0.005)[0]:
                try:
                    buf += os.read(fd, 65536)
                except OSError:
                    pass
            if not asked and buf.rstrip(b" ").endswith(b"anything else stops:"):
                asked = True
                os.write(fd, answer)
            p, st = os.waitpid(pid, os.WNOHANG)
            if p:
                status = os.WEXITSTATUS(st) if os.WIFEXITED(st) else -os.WTERMSIG(st)
                break
        else:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        stop.set()
        th.join(2)
        while select.select([fd], [], [], 0.05)[0]:
            try:
                c = os.read(fd, 65536)
            except OSError:
                break
            if not c:
                break
            buf += c
        back = flags() == was
        os.close(slave)
        os.close(fd)
        return status, buf.decode("utf-8", "replace").replace("\r\n", "\n"), asked, raw, back

    SHELLS = [s for s in ("bash", "dash") if shutil.which(s)]

    def test_account_more_typed_than_one_read_takes_is_still_thrown_away(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            code, out, asked, raw, back = self.flood(shell, 40000)
            self.assertTrue(asked and raw and back, (shell, code, asked, raw, back, out[-300:]))
            self.assertIn("STOPPED", out)
            self.stopped(code, out)

    def test_account_input_that_does_not_stop_is_never_a_yes(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            for size in (300000, None):
                code, out, asked, raw, back = self.flood(shell, size, answer=b"pat\n")
                self.assertIsNotNone(code, "still reading after 25 s")
                self.assertFalse(asked, (shell, size))
                self.assertTrue(raw and back, (shell, raw, back))
                self.assertIn("STOPPED. Something keeps typing", out)
                self.stopped(code, out)

    def test_account_a_signal_while_it_clears_puts_the_terminal_back(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, "Ctrl-C"):
                for size in (0, 100000):
                    code, out, asked, raw, back = self.flood(shell, size, sig=sig)
                    self.assertTrue(raw, (shell, sig, size))
                    self.assertTrue(back, (shell, sig, size))
                    self.assertFalse(asked, (shell, sig, size))
                    self.assertNotEqual(code, 0, (shell, sig, size))
                    self.assertIsNotNone(code, (shell, sig, size))
                    self.assertNotIn("repo create", self.calls())

    def test_account_the_signal_handling_is_taken_off_again(self):
        # after the question a Ctrl-C is the shell's own again: it ends the script and not with our handler's code
        self.add_stub("gh", STUB_GH)
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.tmp)
            os.execve(shutil.which("bash"), self.ARGS, self.env())
        buf, end = b"", time.time() + 30
        while time.time() < end and not buf.endswith(b"anything else stops: "):
            if select.select([fd], [], [], 0.2)[0]:
                buf += os.read(fd, 4096)
        os.kill(pid, signal.SIGTERM)
        for _ in range(100):
            p, st = os.waitpid(pid, os.WNOHANG)
            if p:
                break
            time.sleep(0.05)
        os.close(fd)
        self.assertTrue(p and os.WIFSIGNALED(st) and os.WTERMSIG(st) == signal.SIGTERM, st if p else "still running")
        self.assertNotIn("repo create", self.calls())

    def test_help_shows_the_whole_header_and_nothing_after_it(self):
        for shell in self.SHELLS:
            code, out = self.sh([shutil.which(shell), INSTALL, "--help"])
            self.assertEqual(code, 0)
            with open(INSTALL) as fh:
                want = []
                for line in fh.read().split("\n")[1:]:
                    if not line.startswith("#"):
                        break
                    want.append(re.sub("^# ?", "", line))
            self.assertEqual(out.rstrip("\n").split("\n"), want)
            self.assertIn("--dry-run         change nothing; say what would happen", out)
            self.assertNotIn("GH_HOST", out)

    def test_account_without_the_tools_to_clear_the_terminal_it_does_not_ask(self):
        self.add_stub("gh", STUB_GH)
        for tool in ("stty", "dd", "wc"):
            for shell in self.SHELLS:
                os.rename(os.path.join(self.core, tool), os.path.join(self.tmp, tool))
                code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], "pat", first=b"pat\npat\n")
                os.rename(os.path.join(self.tmp, tool), os.path.join(self.core, tool))
                self.assertFalse(self.asked, (tool, shell))
                self.assertIn("STOPPED. I can't clear", out, (tool, shell))
                self.stopped(code, out)

    def test_account_a_name_piped_in_is_not_the_person(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.sh_tty(["bash", "-c", 'printf "pat\\npat\\n" | bash "$@"', "x"] + self.ARGS[1:], "")
        self.assertTrue(self.asked)
        self.stopped(code, out)

    def test_account_typed_or_pasted_before_the_question_does_not_count(self):
        self.add_stub("gh", STUB_GH)
        for first in (b"pat\npat\npat\n", b"\n" * 4095 + b"pat\n", b"\n" * 600 + b"pat\n" * 600, b"\n", b"x" * 4000 + b"\npat\n"):
            for shell in ("bash", "dash"):
                if not shutil.which(shell):
                    continue
                self.user("42\tpat\n")
                code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], "", first=first)
                self.assertTrue(self.asked, (shell, first[:6], out))
                self.assertIn("STOPPED", out)
                self.stopped(code, out)

    def test_account_question_is_seen_when_output_is_redirected(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.sh_tty(self.ARGS, "", redirect=os.path.join(self.tmp, "out.txt"))
        self.assertIn("GitHub account signed in here: pat", out)
        self.stopped(code, out)

    def test_account_that_changes_while_it_asks_is_not_a_yes(self):
        self.add_stub("gh", STUB_GH)
        for then in ("43\tpat\n", "42\tother\n", ""):
            self.user("42\tpat\n")
            code, out = self.sh_tty(self.ARGS, "pat", before=lambda: self.user(then))
            self.stopped(code, out)
            self.assertTrue(self.asked)
            self.assertIn("A different account is signed in now" if then else "didn't answer when I looked again", out)
            self.assertEqual("not your account?" in out, bool(then), out)

    def test_account_odd_answers_stop_without_asking(self):
        self.add_stub("gh", STUB_GH)
        for bad in ("", "pat\n", "42\t\n", "x\tpat\n", "42\tpa t\n", "42\t-rf\n", "42\tpat\n43\teve\n", "42\tpat;id\n", "\tpat\n"):
            self.user(bad)
            code, out = self.sh_tty(self.ARGS, "pat")
            self.assertFalse(self.asked, repr(bad))
            self.stopped(code, out)

    def test_account_enterprise_names_with_an_underscore_work(self):
        self.add_stub("gh", STUB_GH)
        self.user("7\tname_company\n")
        self.assertEqual(self.sh_tty(self.ARGS, "name_company")[0], 0)
        self.assertIn("gh repo create name_company/my-ai-os --private", self.calls())

    def test_account_is_not_asked_again_when_the_repo_is_already_there(self):
        self.add_stub("gh", STUB_GH)
        self.assertEqual(self.sh_tty(self.ARGS, "pat")[0], 0)
        code, out = self.sh(self.ARGS)
        self.assertEqual(code, 0, out)
        self.assertNotIn("anything else stops", out)

    def test_account_dry_run_shows_it_and_does_not_ask(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.sh_tty(self.ARGS + ["--dry-run"], "pat")
        self.assertEqual((code, self.asked), (0, False), out)
        self.assertIn("signed in on this computer: pat", out)

    def test_account_a_company_github_in_gh_host_is_never_the_one_asked_about(self):
        self.add_stub("gh", STUB_GH)
        self.env_extra["GH_HOST"] = "ghe.company.test"
        code, out = self.sh_tty(self.ARGS, "pat")
        self.assertEqual(code, 0, out)
        self.assertIn("signed in on this computer: pat", out)
        self.assertNotIn("company-me", out)
        self.assertNotIn("WRONG HOST", self.calls())
        self.assertIn("gh repo create pat/my-ai-os --private", self.calls())

    def test_account_every_sign_in_command_we_print_names_github(self):
        # it's typed in the person's own shell, where GH_HOST may name another GitHub
        self.add_stub("gh", STUB_GH)
        outs = [self.sh_tty(self.ARGS, "no")[1]]
        self.env_extra["STUB_GH_AUTH"] = "0"
        outs += [self.sh_tty(self.ARGS)[1], self.sh(self.ARGS + ["--dry-run"])[1]]
        for out in outs:
            found = re.findall(r"gh auth log(?:in|out)[^\n]*", out)
            self.assertTrue(found, out)
            for f in re.split(r"(?=gh auth log)", "".join(found)):
                if f:
                    self.assertTrue(f.startswith(("gh auth login --hostname github.com", "gh auth logout --hostname github.com")), f)

    def test_account_a_token_in_the_environment_is_named_and_never_shown(self):
        self.add_stub("gh", STUB_GH)
        for names in (("GH_TOKEN",), ("GITHUB_TOKEN",), ("GH_TOKEN", "GITHUB_TOKEN"), ()):
            self.env_extra.update({n: (DUMMY_SECRET if n in names else None) for n in ("GH_TOKEN", "GITHUB_TOKEN")})
            for say, who in (("no", "42\tpat\n"), ("pat", "x\n")):
                self.user(who)
                code, out = self.sh_tty(self.ARGS, say)
                self.stopped(code, out)
                self.assertNotIn(DUMMY_SECRET, out)
                for n in ("GH_TOKEN", "GITHUB_TOKEN"):
                    self.assertEqual(n + " is set" in out, n in names, (names, out))
                self.assertEqual("unset" in out, bool(names), out)
        # a bad token makes gh say "not signed in" (seen with the real gh 2.86.0): named there too
        self.env_extra["STUB_GH_AUTH"] = "0"
        for dry in ([], ["--dry-run"]):
            self.env_extra.update({"GH_TOKEN": DUMMY_SECRET, "GITHUB_TOKEN": None})
            out = self.sh(self.ARGS + dry)[1]
            self.assertIn("GH_TOKEN is set", out)
            self.assertNotIn(DUMMY_SECRET, out)
            self.env_extra["GH_TOKEN"] = None
            self.assertNotIn("is set", self.sh(self.ARGS + dry)[1])
        self.env_extra["STUB_GH_AUTH"] = "1"
        self.env_extra.update({"GH_TOKEN": "", "GITHUB_TOKEN": ""})      # gh ignores an empty one
        self.user("42\tpat\n")
        self.assertNotIn("is set", self.sh_tty(self.ARGS, "no")[1])

    def test_account_dry_run_signed_out_shows_the_whole_preview(self):
        self.add_stub("gh", STUB_GH)
        self.env_extra["STUB_GH_AUTH"] = "0"
        for run in (lambda: self.sh(self.ARGS + ["--dry-run"]), lambda: self.sh_tty(self.ARGS + ["--dry-run"])):
            code, out = run()
            self.assertEqual(code, 0, out)
            self.assertIn("not signed in: account unknown", out)
            self.assertNotIn("a real run would stop before", out)
            for part in ("would run: (cd", "gh repo create my-ai-os --private", "4. Rules files", "would copy templates/CLAUDE.md", "5. Your AI harness", "6. Health check", "== Next"):
                self.assertIn(part, out)
            self.assertNotIn("repo create", self.calls())
            self.assertFalse(os.path.exists(os.path.join(self.home, "my-ai-os")))

    def test_account_dry_run_signed_in_but_no_account_does_not_say_signed_out(self):
        self.add_stub("gh", STUB_GH)
        for odd in ("", "x\n", "42\t-rf\n"):
            self.user(odd)
            code, out = self.sh(self.ARGS + ["--dry-run"])
            self.assertEqual(code, 0, out)
            self.assertIn("GitHub: signed in", out)
            self.assertIn("account unknown: a real run would stop before making anything", out)
            self.assertNotIn("not signed in", out)
            self.assertIn("6. Health check", out)

    def test_account_an_error_from_github_is_not_an_account(self):
        self.add_stub("gh", STUB_GH.replace('"api user")', '"api user") echo \'{"message":"Bad credentials","status":"401"}\'; exit 1 ;;\n  "api user-x")'))
        code, out = self.sh_tty(self.ARGS, "pat")
        self.assertFalse(self.asked)
        self.assertNotIn("Bad credentials", out)
        self.stopped(code, out)

    def test_account_terminal_is_put_back_as_it_was(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.sh_tty(["bash", "-c", 'a=$(stty -g); bash "$@"; b=$(stty -g); [ "$a" = "$b" ] && echo TTY-SAME', "x"] + self.ARGS[1:], "pat")
        self.assertIn("TTY-SAME", out)

    def test_missing_git_stops_with_instructions(self):
        self.have_git = False
        self.add_stub("gh", STUB_GH)
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("xcode-select --install", out)
        self.assertIn("sudo apt install git", out)
        self.assertNotIn("repo create", self.calls())

    def test_missing_gh_stops_with_instructions(self):
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("https://cli.github.com", out)

    def test_not_signed_in_tells_person_to_log_in_and_does_nothing(self):
        self.add_stub("gh", STUB_GH)
        self.env_extra["STUB_GH_AUTH"] = "0"
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("gh auth login", out)
        self.assertNotIn("auth login", self.calls())  # the script never runs it itself
        self.assertNotIn("repo create", self.calls())
        self.assertFalse(os.path.exists(os.path.join(self.home, "my-ai-os")))

    def test_dry_run_changes_nothing(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.install("--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("DRY RUN", out)
        self.assertIn("would run:", out)
        self.assertNotIn("repo create", self.calls())
        self.assertFalse(os.path.exists(os.path.join(self.home, "my-ai-os")))

    def test_dry_run_when_not_signed_in_still_reports(self):
        self.add_stub("gh", STUB_GH)
        self.env_extra["STUB_GH_AUTH"] = "0"
        code, out = self.install("--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("gh auth login", out)

    def test_real_run_creates_private_repo_rules_and_runs_doctor(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.install()
        self.assertEqual(code, 0, out)
        d = os.path.join(self.home, "my-ai-os")
        self.assertIn("gh repo create pat/my-ai-os --private --template Built-Simple/ai-os --clone", self.calls())
        self.assertTrue(os.path.isfile(os.path.join(d, "CLAUDE.md")))
        self.assertTrue(os.path.isfile(os.path.join(d, "AGENTS.md")))
        self.assertIn("aios-doctor: checking my-ai-os", out)
        self.assertIn("blanks like <OWNER>", out)   # fresh template: doctor says what is left
        self.assertIn("vendor's own installer", out)  # claude not installed: prints, never installs
        self.assertNotIn("sudo", self.calls())

    def test_rerun_is_safe_and_keeps_edits(self):
        self.add_stub("gh", STUB_GH)
        self.install()
        d = os.path.join(self.home, "my-ai-os")
        with open(os.path.join(d, "CLAUDE.md"), "w") as fh:
            fh.write("# My rules, filled in\n")
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("Using the existing repo", out)
        self.assertEqual(self.calls().count("repo create"), 1)
        with open(os.path.join(d, "CLAUDE.md")) as fh:
            self.assertEqual(fh.read(), "# My rules, filled in\n")

    def test_refuses_non_empty_non_repo_folder(self):
        self.add_stub("gh", STUB_GH)
        d = os.path.join(self.home, "my-ai-os")
        os.makedirs(d)
        with open(os.path.join(d, "keep.txt"), "w") as fh:
            fh.write("mine")
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("will not touch", out)
        self.assertTrue(os.path.isfile(os.path.join(d, "keep.txt")))
        self.assertNotIn("repo create", self.calls())

    def test_installed_harness_is_reported_not_reinstalled(self):
        self.add_stub("gh", STUB_GH)
        self.add_stub("claude")
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("claude: found", out)
        self.assertNotIn("vendor's own installer", out)

    def test_never_prints_credentials_or_asks(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.install()
        self.assertNotIn(DUMMY_SECRET, out)
        self.assertNotIn(DUMMY_SECRET, self.calls())
        self.assertNotRegex(self.calls(), r"auth (login|token)")

    def test_unknown_option_and_harness_rejected(self):
        self.assertEqual(self.install("--bogus")[0], 2)
        self.assertEqual(self.install("--harness", "nope")[0], 2)

    def test_script_never_pipes_downloads_or_uses_sudo_itself(self):
        with open(INSTALL) as fh:
            code_lines = [l for l in fh if not l.lstrip().startswith("#")]
        text = "".join(code_lines)
        self.assertNotRegex(text, r"curl[^\n]*\|")
        self.assertNotRegex(text, r"(^|[;&|\s])sudo\s+(?!apt install git)")


class DoctorHelpers(Base):
    def make_repo(self, filled=True, push=True):
        d = os.path.join(self.tmp, "repo")
        shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        rules = "# Rules\nFilled in for Sam.\n" if filled else None
        if rules:
            for f in ("CLAUDE.md", "AGENTS.md"):
                with open(os.path.join(d, f), "w") as fh:
                    fh.write(rules + "SECRET_LOOKING_TEXT=%s\n" % DUMMY_SECRET)
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.test"]
        git_init(d)
        subprocess.run(["git", "add", "-A"], cwd=d, check=True)
        subprocess.run(g + ["commit", "-q", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "remote", "add", "origin", "https://github.com/pat/my-ai-os.git"], cwd=d, check=True)
        subprocess.run(["git", "config", "remote.origin.pushurl", self.remote], cwd=d, check=True)
        if push:
            subprocess.run(["git", "push", "-q", "-u", "origin", "main"], cwd=d, check=True)
        return d

    def upstream(self, *tags):
        up = os.path.join(self.tmp, "upstream")
        git_init(up)
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.test"]
        subprocess.run(g + ["commit", "-q", "--allow-empty", "-m", "r"], cwd=up, check=True)
        for t in tags:
            subprocess.run(["git", "tag", t], cwd=up, check=True)
        self.env_extra["AIOS_UPSTREAM"] = up

    def green(self):
        self.add_stub("gh", STUB_GH)
        self.add_stub("claude")
        self.add_stub("bw")
        self.upstream("v0.1.0")
        return self.make_repo()

    def doctor(self, d, *extra):
        return self.sh(["python3", DOCTOR, "--dir", d, *extra])

class DoctorTests(DoctorHelpers):
    def test_all_green_exits_zero(self):
        d = self.green()
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("All required checks passed", out)
        self.assertIn("up to date", out)
        self.assertNotIn("[FIX]", out)

    def test_output_never_contains_tokens_or_file_content(self):
        d = self.green()
        code, out = self.doctor(d)
        self.assertNotIn(DUMMY_SECRET, out)
        self.assertNotIn("Filled in for Sam", out)

    def test_placeholders_left_fails_with_one_fix(self):
        self.add_stub("gh", STUB_GH); self.add_stub("claude"); self.upstream("v0.1.0")
        d = self.make_repo(filled=False)
        shutil.copy(os.path.join(d, "templates", "CLAUDE.md"), os.path.join(d, "CLAUDE.md"))
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("rules file is filled in", out)
        self.assertIn("blanks left", out)
        self.assertEqual(out.count("fix:") , out.count("[FIX]") + out.count("[note]"))

    def test_html_comment_placeholder_is_not_counted(self):
        d = self.green()
        with open(os.path.join(d, "CLAUDE.md"), "w") as fh:
            fh.write("# Rules\n<!-- Replace every <PLACEHOLDER> -->\nDone.\n")
        subprocess.run(["git", "add", "-A"], cwd=d, check=True)
        self.assertEqual(self.doctor(d)[0], 0)

    def test_a_company_github_in_gh_host_is_never_the_one_checked(self):
        d = self.green()
        self.env_extra["GH_HOST"] = "ghe.company.test"
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertNotIn("WRONG HOST", self.calls())

    def test_the_commands_it_prints_mean_github(self):
        self.add_stub("gh", STUB_GH)
        self.env_extra["STUB_GH_AUTH"] = "0"
        d = self.make_repo(push=False)
        outs = [self.doctor(d)[1]]
        subprocess.run(["git", "remote", "remove", "origin"], cwd=d, check=True)
        outs.append(self.doctor(d)[1])
        os.unlink(os.path.join(self.stubs, "gh"))
        outs.append(self.doctor(d)[1])
        self.assertNotIn("NO HOST", self.calls())
        for out in outs:
            for f in re.findall(r"gh auth login[^\n]*", out):
                self.assertTrue(f.startswith("gh auth login --hostname github.com"), f)
            for f in re.findall(r"[^\n]*gh repo create[^\n]*", out):
                self.assertIn("GH_HOST=github.com gh repo create", f)
        self.assertIn("gh auth login --hostname github.com", "".join(outs))
        self.assertIn("GH_HOST=github.com gh repo create", outs[1])

    def test_each_line_that_says_sign_in_names_the_token(self):
        d = self.make_repo()
        for gh in (True, False):
            if gh:
                self.add_stub("gh", STUB_GH)
                self.env_extra["STUB_GH_AUTH"] = "0"
            else:
                os.unlink(os.path.join(self.stubs, "gh"))
            for n in ("GH_TOKEN", "GITHUB_TOKEN"):
                self.env_extra.update({"GH_TOKEN": None, "GITHUB_TOKEN": None})
                self.env_extra[n] = DUMMY_SECRET
                out = self.doctor(d)[1]
                self.assertNotIn(DUMMY_SECRET, out)
                lines = [l for l in out.splitlines() if "gh auth login" in l]
                self.assertEqual(len(lines), 2, out)
                for line in lines:
                    self.assertIn("(%s is set in this terminal and is used before any sign-in: run  unset %s  first)" % (n, n), line)

    def test_a_token_that_makes_it_say_signed_out_is_named_and_not_shown(self):
        self.add_stub("gh", STUB_GH)
        d = self.make_repo()
        self.env_extra["STUB_GH_AUTH"] = "0"
        for n in ("GH_TOKEN", "GITHUB_TOKEN"):
            self.env_extra.update({"GH_TOKEN": None, "GITHUB_TOKEN": None})
            self.assertNotIn("is set", self.doctor(d)[1])
            self.env_extra[n] = DUMMY_SECRET
            out = self.doctor(d)[1]
            self.assertIn(n + " is set", out)
            self.assertNotIn(DUMMY_SECRET, out)

    OTHER = ("https://github.com/someone/else.git", "https://ghe.company.test/pat/other.git")

    def remotes(self, d, *pairs):
        for n in subprocess.run(["git", "remote"], cwd=d, capture_output=True, text=True).stdout.split():
            subprocess.run(["git", "remote", "remove", n], cwd=d, check=True)
        for n, url in pairs:
            subprocess.run(["git", "remote", "add", n, url], cwd=d, check=True)

    def test_the_repo_checked_is_origin_whatever_other_remotes_there_are(self):
        d = self.green()
        for origin in ("https://github.com/pat/my-ai-os.git", "https://github.com/pat/my-ai-os", "git@github.com:pat/my-ai-os.git"):
            for other in self.OTHER:
                for n in ("upstream", "template", "github", "a", "z"):
                    for pairs in ((("origin", origin), (n, other)), ((n, other), ("origin", origin))):
                        self.remotes(d, *pairs)
                        for private in ("true", "false"):
                            self.env_extra["STUB_GH_PRIVATE"] = private
                            out = self.doctor(d)[1]
                            self.assertEqual("[ok]   this repo is private" in out, private == "true", (pairs, out))
                            if private == "false":
                                self.assertIn("GH_HOST=github.com gh repo edit pat/my-ai-os --visibility private", out)
        self.assertNotIn("WRONG REPO", self.calls())

    def test_an_origin_that_is_not_on_github_cannot_be_checked(self):
        d = self.green()
        for origin in ("https://ghe.company.test/pat/my-ai-os.git", "git@ghe.company.test:pat/my-ai-os.git", "/srv/pat/my-ai-os.git",
                       "https://github.com.evil.test/pat/my-ai-os.git", "https://evil.test/github.com/pat/my-ai-os.git", "https://evil.test/https://github.com/pat/my-ai-os.git", "evil.test:git@github.com:pat/my-ai-os.git",
                       "https://github.com/pat", "https://github.com/pat/my-ai-os/more", None):
            for other in (None,) + self.OTHER + ("https://github.com/pat/my-ai-os.git",):
                pairs = [(n, u) for n, u in (("origin", origin), ("upstream", other)) if u]
                if not pairs:
                    continue
                self.remotes(d, *pairs)
                for private in ("true", "false"):
                    self.env_extra["STUB_GH_PRIVATE"] = private
                    code, out = self.doctor(d)
                    self.assertEqual(code, 1)
                    self.assertIn("[FIX]  this repo is private: ", out)
                    self.assertIn("origin isn't on github.com" if origin else "no remote called origin", out)
                    self.assertNotIn("gh repo edit", out)
                    self.assertNotIn("repo view", self.calls())

    def test_the_make_it_private_command_means_github(self):
        d = self.green()
        self.env_extra["STUB_GH_PRIVATE"] = "false"
        out = self.doctor(d)[1]
        self.assertIn("gh repo edit", out)
        self.assertEqual(out.count("gh repo edit"), out.count("GH_HOST=github.com gh repo edit"), out)

    def test_public_repo_fails(self):
        d = self.green()
        self.env_extra["STUB_GH_PRIVATE"] = "false"
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("PUBLIC", out)
        self.assertIn("gh repo edit pat/my-ai-os --visibility private", out)

    def test_not_signed_in_fails(self):
        d = self.green()
        self.env_extra["STUB_GH_AUTH"] = "0"
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("gh auth login", out)

    def test_unpushed_commit_fails(self):
        d = self.green()
        with open(os.path.join(d, "new.md"), "w") as fh:
            fh.write("x")
        subprocess.run(["git", "add", "-A"], cwd=d, check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", "x"], cwd=d, check=True)
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("1 commit(s) are not pushed", out)

    def test_uncommitted_changes_are_a_note_not_a_failure(self):
        d = self.green()
        with open(os.path.join(d, "scratch.md"), "w") as fh:
            fh.write("x")
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("not committed", out)

    def test_no_remote_fails(self):
        d = self.green()
        subprocess.run(["git", "remote", "remove", "origin"], cwd=d, check=True)
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("no remote", out)

    def test_no_harness_fails(self):
        self.add_stub("gh", STUB_GH); self.upstream("v0.1.0")
        d = self.make_repo()
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("none of claude", out)

    def test_harness_version_reported(self):
        d = self.green()
        self.assertIn("Claude Code 9.9.9", self.doctor(d)[1])

    def test_no_password_manager_is_only_a_note(self):
        self.add_stub("gh", STUB_GH); self.add_stub("claude"); self.upstream("v0.1.0")
        d = self.make_repo()
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("[note]", out)
        self.assertIn("connectors.md", out)

    def test_releases_behind(self):
        d = self.green()
        shutil.rmtree(os.path.join(self.tmp, "upstream"))
        self.upstream("v0.1.0", "v0.2.0", "v0.3.0", "not-a-release")
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("2 releases behind", out)
        self.assertIn("0.3.0", out)

    def test_offline_skips_release_check(self):
        d = self.green()
        code, out = self.doctor(d, "--offline")
        self.assertEqual(code, 0)
        self.assertIn("offline", out)

    def test_unreachable_upstream_is_skipped(self):
        d = self.green()
        self.env_extra["AIOS_UPSTREAM"] = os.path.join(self.tmp, "nowhere.git")
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("skipped", out)

    def test_not_a_repo(self):
        self.add_stub("gh", STUB_GH)
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)
        code, out = self.doctor(empty)
        self.assertEqual(code, 1)
        self.assertIn("not a git repo", out)

    def test_missing_git(self):
        self.have_git = False
        self.add_stub("gh", STUB_GH)
        code, out = self.doctor(self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("git was not found", out)


if __name__ == "__main__":
    unittest.main()
