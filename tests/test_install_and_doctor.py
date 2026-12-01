"""Tests for install.sh and tools/aios-doctor, using stub gh / claude on PATH.

No network, no real sign-in, no real GitHub. Run: tools/run-tests
"""
import os
import pty
import re
import select
import shutil
import stat
import subprocess
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(ROOT, "install.sh")
DOCTOR = os.path.join(ROOT, "tools", "aios-doctor")
CORE_TOOLS = ["bash", "sh", "env", "python3", "uname", "dirname", "basename", "ls", "mkdir",
              "rmdir", "cp", "cat", "grep", "sed", "head", "cut", "rm", "true", "mv", "tr", "dd"]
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
        self.gitconfig = os.path.join(self.tmp, "gitconfig")
        self.identity("[user]\n\tname = t\n\temail = t@example.test\n")

    def path(self):
        parts = [self.stubs, self.core]
        if self.have_git:
            parts.insert(1, self.git_dir)
        return os.pathsep.join(parts)

    def env(self):
        e = {"PATH": self.path(), "HOME": self.home, "STUB_LOG": self.log,
             "STUB_TEMPLATE": ROOT, "STUB_REMOTE": self.remote,
             "GH_TOKEN": DUMMY_SECRET, "GIT_CONFIG_GLOBAL": self.gitconfig,
             "GIT_CONFIG_SYSTEM": os.devnull,
             "AIOS_EXTRA_PATH": ""}   # a real Mac's Homebrew must not leak into the tests
        e.update(self.env_extra)
        return {k: v for k, v in e.items() if v is not None}   # None = leave it unset

    def add_stub(self, name, text=None):
        write_exe(os.path.join(self.stubs, name), text or STUB_VERSIONED % name)

    def identity(self, text):
        with open(self.gitconfig, "w") as fh:
            fh.write(text)

    def calls(self):
        with open(self.log) as fh:
            return fh.read()

    def sh(self, args, cwd=None):
        p = subprocess.run(args, cwd=cwd or self.tmp, env=self.env(), capture_output=True,
                           text=True, stdin=subprocess.DEVNULL, timeout=120, start_new_session=True)
        return p.returncode, p.stdout + p.stderr

    def sh_tty(self, args, answer="pat", first=b"", before=None, redirect=None, stdin=None):
        """Run with a terminal of its own, and answer the account question the way a person would."""
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.tmp)
            if stdin:
                os.dup2(os.open(stdin, os.O_RDONLY), 0)
            if redirect:
                f = os.open(redirect, os.O_WRONLY | os.O_CREAT, 0o600)
                os.dup2(f, 1)
                os.dup2(f, 2)
            os.execvpe(shutil.which(args[0]), args, self.env())
        early = bool(first)
        if first:
            os.set_blocking(fd, False)
            try:
                while first:
                    first = first[os.write(fd, first):]
            except BlockingIOError:
                pass
            os.set_blocking(fd, True)
        # a name: answered with the code shown. A list: one function a question, given the code; None is Ctrl-D, past its end Enter
        say = answer if isinstance(answer, list) else [lambda c: answer if answer is None else "%s %s" % (answer, c)]
        buf, asked, end, at = b"", 0, time.time() + 60, 0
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
            m = None if len(buf) == at else re.search(rb"this code: (\S+)\r?\n(?:(?!this code).)*is a no\): ", buf[at:], re.S)
            if m:
                at += m.end()
                if early:                        # an early line has answered this one already: it's the last one shown that waits
                    more = re.search(rb"this code: \S+\r?\n(?:(?!this code).)*is a no\): ", buf[at:], re.S)
                    if more or select.select([fd], [], [], 0.3)[0]:
                        if not more:
                            continue
                        m = re.search(rb"this code: (\S+)\r?\n(?:(?!this code).)*is a no\): ", buf[at:], re.S)
                        at += m.end()
                if asked == 0 and before:
                    before()
                a = say[asked](m.group(1).decode()) if asked < len(say) else ""
                asked += 1
                os.write(fd, b"\x04" if a is None else a.encode() if a.endswith("\x04") else a.encode() + b"\n")
        asked = bool(asked)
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

    def test_account_is_shown_and_the_name_alone_is_not_a_yes(self):
        self.add_stub("gh", STUB_GH)
        for bad in ("", "y", "yes", "pat", "other", None):
            code, out = self.sh_tty(self.ARGS, [lambda c, bad=bad: bad] * 3)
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

    SHELLS = [s for s in ("bash", "dash") if shutil.which(s)]

    def codes(self, out):
        return re.findall(r"this code: (\S+)", out)

    def test_account_only_the_exact_name_and_this_code_are_a_yes(self):
        self.add_stub("gh", STUB_GH)
        wrong = (lambda c: "pat", lambda c: c, lambda c: "pat" + c, lambda c: "pat  " + c, lambda c: " pat " + c, lambda c: "pat " + c + " ",
                 lambda c: "PAT " + c, lambda c: "Pat " + c, lambda c: "patx " + c, lambda c: "pat x " + c, lambda c: "pat " + c[:3], lambda c: "pat " + c + "A",
                 lambda c: "pat " + c[::-1] + "Z", lambda c: "pat " + c[:3] + ("A" if c[3] != "A" else "B"), lambda c: "pat " + ("A" if c[0] != "A" else "B") + c[1:], lambda c: "pat ****", lambda c: "pat ????", lambda c: "* " + c, lambda c: "pat\t" + c, lambda c: "pat ", lambda c: " " + c, lambda c: "-n " + c)
        for shell in self.SHELLS:
            for k in range(0, len(wrong), 3):
                code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], list(wrong[k:k + 3]) + [lambda c: "x"] * 3)
                self.stopped(code, out)
                self.assertEqual(len(self.codes(out)), 3, out)
                self.assertIn("STOPPED. Nothing was made", out)

    def test_account_the_code_in_any_case_and_on_any_of_three_tries(self):
        self.add_stub("gh", STUB_GH)
        n = 0
        for shell in self.SHELLS:
            for say in (lambda c: "pat " + c, lambda c: "pat " + c.lower(), lambda c: "pat " + c[:2].lower() + c[2:]):
                for before in (0, 1, 2):
                    n += 1
                    code, out = self.sh_tty([shutil.which(shell), INSTALL, "--dir", os.path.join(self.home, "os%d" % n)], [lambda c: ""] * before + [say])
                    self.assertEqual(code, 0, (shell, before, out))
                    self.assertEqual(len(self.codes(out)), before + 1)
                    self.reset_remote()

    def reset_remote(self):
        self.remote = os.path.join(self.tmp, "remote-%d.git" % len(os.listdir(self.tmp)))
        git_init(self.remote, bare=True)

    def test_account_an_old_code_is_no_good_for_a_new_question(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            seen = []
            old = lambda c: (seen.append(c), "pat " + (seen[0] if len(seen) > 1 else "ZZZZ9"))[1]
            code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], [old, old, old])
            self.stopped(code, out)
            self.assertEqual(len(set(self.codes(out))), 3, "four letters of 31 three times: 1 in 300000 that two are alike")

    def test_account_codes_have_no_look_alikes_and_are_not_predictable(self):
        with open(INSTALL) as fh:
            part = re.search(r"^CODE_CHARS=.*\nnew_code\(\) .*$", fh.read(), re.M).group(0)
        for shell in self.SHELLS:
            out = subprocess.run([shell, "-c", part + "; for i in $(seq 400); do new_code; done"], capture_output=True, text=True).stdout.split()
            self.assertEqual(len(out), 400)
            self.assertGreater(len(set(out)), 390)
            self.assertEqual(set("".join(out)), set("ABCDEFGHJKMNPQRSTUVWXYZ23456789"))
            self.assertEqual({len(c) for c in out}, {4})

    def test_account_no_code_no_question(self):
        self.add_stub("gh", STUB_GH)
        for tool in ("dd", "tr", "cut"):
            for how in ("#!/bin/sh\nexit 1\n", "#!/bin/sh\necho\n", "#!/bin/sh\necho abcd\n", "#!/bin/sh\nprintf AB\n"):
                write_exe(os.path.join(self.stubs, tool), how)
                for shell in self.SHELLS:
                    code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:])
                    self.assertFalse(self.asked, (tool, how, shell, out))
                    self.assertIn("STOPPED. I can't make a code", out)
                    self.stopped(code, out)
            os.unlink(os.path.join(self.stubs, tool))

    def test_account_the_code_is_on_the_terminal_and_nowhere_else(self):
        self.add_stub("gh", STUB_GH)
        write_exe(os.path.join(self.stubs, "printenv-all"), "#!/bin/sh\nenv\n")
        for shell in self.SHELLS:
            log = os.path.join(self.tmp, "out-" + shell)
            code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], [lambda c: "", lambda c: "no"], redirect=log)
            c = self.codes(out)
            self.assertEqual(len(c), 3, out)
            with open(log) as fh:
                text = fh.read() + self.calls()
            self.assertIn("STOPPED", text)
            for x in c:
                self.assertNotIn(x, text)
        with open(INSTALL) as fh:
            s = fh.read()
        for line in s.splitlines():
            if re.search(r"\$\{?_code", line) and "printf" in line:
                self.assertIn(">/dev/tty", line)
        self.assertEqual(s.count("unset _code _said _ans"), 2)      # before the first question, and after each answer
        self.assertNotIn("export _code", s)

    def test_account_the_code_is_not_handed_to_the_programs_it_starts(self):
        # a variable of that name that somebody exported would carry it into every program's environment
        self.add_stub("gh", STUB_GH)
        seen = os.path.join(self.tmp, "seen")
        for tool in ("tr", "cut", "dd"):
            real = shutil.which(tool)
            write_exe(os.path.join(self.stubs, tool), '#!/bin/sh\n/usr/bin/env >> "%s"\necho "$0 $*" >> "%s"\nexec %s "$@"\n' % (seen, seen, real))
        self.env_extra.update({"_code": "x", "_said": "x", "_ans": "x"})
        for n, shell in enumerate(self.SHELLS):
            code, out = self.sh_tty([shutil.which(shell), INSTALL, "--dir", os.path.join(self.home, "h%d" % n)], [lambda c: "", lambda c: "pat " + c])
            self.assertEqual(code, 0, out)
            with open(seen) as fh:
                text = fh.read()
            for c in self.codes(out):
                self.assertNotIn(c, text.replace("ABCDEFGHJKMNPQRSTUVWXYZ23456789", "").replace("ABCDEFGHJKMNPQRSTUVWXYZ", ""))
            self.reset_remote()

    def test_account_what_was_typed_before_is_only_wrong_answers(self):
        self.add_stub("gh", STUB_GH)
        for first in (b"pat\npat\npat\n", b"pat AAAA\n" * 3, b"\n" * 4095 + b"pat\n", b"x" * 4000 + b"\npat\n\n", b"pat\n" * 900):
            for shell in self.SHELLS:
                code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], [lambda c: "no"] * 3, first=first)
                self.assertIn("STOPPED", out)
                self.stopped(code, out)

    def test_account_the_answer_comes_from_the_terminal_whatever_stdin_is(self):
        self.add_stub("gh", STUB_GH)
        f = os.path.join(self.tmp, "answers")
        with open(f, "w") as fh:
            fh.write("pat\n" * 50)
        for n, shell in enumerate(self.SHELLS):
            for m, i in enumerate((f, os.devnull)):
                code, out = self.sh_tty([shutil.which(shell), INSTALL, "--dir", os.path.join(self.home, "s%d%d" % (n, m))], "pat", stdin=i)
                self.assertEqual(code, 0, (shell, i, out))
                self.reset_remote()

    def test_account_a_name_that_is_the_code_is_not_both(self):
        self.add_stub("gh", STUB_GH)
        write_exe(os.path.join(self.stubs, "dd"), "#!/bin/sh\necho AB2C\n")
        self.user("42\tAB2C\n")
        for n, shell in enumerate(self.SHELLS):
            open(self.log, "w").close()
            code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], [lambda c: "AB2C"] * 3)
            self.stopped(code, out)
            self.assertEqual(self.codes(out), ["AB2C"] * 3)
            code, out = self.sh_tty([shutil.which(shell), INSTALL, "--dir", os.path.join(self.home, "n%d" % n)], [lambda c: "AB2C ab2c"])
            self.assertEqual(code, 0, out)
            self.reset_remote()

    def test_account_one_early_line_uses_one_try(self):
        self.add_stub("gh", STUB_GH)
        for n, shell in enumerate(self.SHELLS):
            code, out = self.sh_tty([shutil.which(shell), INSTALL, "--dir", os.path.join(self.home, "e%d" % n)], "pat", first=b"\n")
            self.assertEqual(code, 0, out)
            self.reset_remote()

    def test_account_input_that_does_not_stop_is_three_wrong_answers(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            for unit in (b"pat\n", b"\n", b"pat ABCD\n"):
                pid, fd = pty.fork()
                if pid == 0:
                    os.chdir(self.tmp)
                    os.execve(shutil.which(shell), [shell] + self.ARGS[1:], self.env())
                os.set_blocking(fd, False)
                buf, end, st = b"", time.time() + 25, None
                while time.time() < end and st is None:
                    try:
                        os.write(fd, unit * 50)
                    except (BlockingIOError, OSError):
                        pass
                    try:
                        buf += os.read(fd, 65536)
                    except (BlockingIOError, OSError):
                        time.sleep(0.005)
                    p, x = os.waitpid(pid, os.WNOHANG)
                    st = x if p else None
                if st is None:
                    os.kill(pid, 9)
                    os.waitpid(pid, 0)
                os.close(fd)
                self.assertEqual(st, 256, (shell, unit, buf[-300:]))
                self.assertNotIn("repo create", self.calls())

    def test_account_the_end_of_input_stops_at_once(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            for end in (lambda c: None, lambda c: "pat " + c + "\x04\x04"):      # the right answer without its Enter is no answer
                code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:], [end])
                self.stopped(code, out)
                self.assertEqual(len(self.codes(out)), 1, out)

    def test_account_a_ctrl_c_at_the_question_ends_it(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            pid, fd = pty.fork()
            if pid == 0:
                os.chdir(self.tmp)
                os.execve(shutil.which(shell), [shell] + self.ARGS[1:], self.env())
            buf, end = b"", time.time() + 30
            while time.time() < end and not buf.endswith(b"is a no): "):
                if select.select([fd], [], [], 0.2)[0]:
                    buf += os.read(fd, 4096)
            os.write(fd, b"\x03")
            for _ in range(100):
                p, st = os.waitpid(pid, os.WNOHANG)
                if p:
                    break
                time.sleep(0.05)
            os.close(fd)
            self.assertTrue(p and st != 0, (shell, st if p else "still running"))
            self.assertNotIn("repo create", self.calls())

    def test_account_the_script_never_touches_the_terminals_modes_or_signals(self):
        with open(INSTALL) as fh:
            code = "\n".join(line for line in fh.read().splitlines() if not line.strip().startswith("#"))
        for word in ("stty", "trap "):
            self.assertNotIn(word, code)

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

    NO_NAME = ("", "[user]\n\tname = t\n", "[user]\n\temail = t@example.test\n", "[user]\n\tname =\n\temail = t@example.test\n",
               "[user]\n\tname = t\n\temail = \"  \"\n", "[user]\n\tname = \" \\t\"\n\temail = t@example.test\n")

    def test_no_git_name_stops_before_the_repo_and_says_how(self):
        self.add_stub("gh", STUB_GH)
        for shell in self.SHELLS:
            for text in self.NO_NAME:
                self.identity(text)
                code, out = self.sh_tty([shutil.which(shell)] + self.ARGS[1:])
                self.assertEqual(code, 1, (shell, text, out))
                self.assertNotIn("repo create", self.calls())
                self.assertFalse(os.path.exists(os.path.join(self.home, "my-ai-os")))
                self.assertIn('git config --global user.email "42+pat@users.noreply.github.com"', out)
                self.assertIn('git config --global user.name "pat"', out)
                self.assertIn("run this script again", out)

    def test_git_name_is_asked_for_only_after_the_account_is_yours(self):
        self.add_stub("gh", STUB_GH)
        self.identity("")
        code, out = self.sh_tty(self.ARGS, "no")
        self.stopped(code, out)
        self.assertNotIn("users.noreply", out)

    def test_git_name_doing_what_it_says_is_enough(self):
        self.add_stub("gh", STUB_GH)
        self.identity("")
        self.sh_tty(self.ARGS)
        for line in ("user.name", "user.email"):
            out = self.sh_tty(self.ARGS)[1]
            cmd = re.search(r"git config --global %s \"[^\"]+\"" % line, out).group(0)
            subprocess.run(cmd, shell=True, check=True, env=self.env())
        self.assertEqual(self.sh_tty(self.ARGS)[0], 0)
        self.assertIn("gh repo create", self.calls())

    def test_git_name_of_the_folder_you_stand_in_does_not_count(self):
        # it would be that repo's own name, not the new one's
        self.add_stub("gh", STUB_GH)
        self.identity("")
        git_init(self.tmp)
        for k in ("name", "email"):
            subprocess.run(["git", "config", "user." + k, "t@example.test"], cwd=self.tmp, check=True)
        code, out = self.sh_tty(self.ARGS)
        self.assertEqual(code, 1, out)
        self.env_extra["GIT_DIR"] = os.path.join(self.tmp, ".git")
        code, out = self.sh_tty(self.ARGS)
        self.assertEqual(code, 1, out)
        self.assertNotIn("repo create", self.calls())

    def test_git_name_dry_run_says_so_and_goes_on(self):
        self.add_stub("gh", STUB_GH)
        self.identity("")
        for auth in ("1", "0"):
            self.env_extra["STUB_GH_AUTH"] = auth
            code, out = self.sh(self.ARGS + ["--dry-run"])
            self.assertEqual(code, 0, out)
            self.assertIn("git has no name or address", out)
            self.assertIn("6. Health check", out)
        self.assertIn("https://github.com/settings/emails", out)
        self.assertNotIn("+@", out)
        self.identity("[user]\n\tname = t\n\temail = t@example.test\n")
        self.assertNotIn("git has no name", self.sh(self.ARGS + ["--dry-run"])[1])

    def test_git_name_is_not_needed_for_a_repo_that_is_there(self):
        self.add_stub("gh", STUB_GH)
        self.assertEqual(self.sh_tty(self.ARGS)[0], 0)
        self.identity("")
        self.assertEqual(self.sh(self.ARGS)[0], 0)

    def test_clone_command_means_github_and_warns_of_the_distro_gh(self):
        self.add_stub("gh", STUB_GH.replace('"repo create")', '"repo create") exit 1 ;;\n  "repo create-x")'))
        out = self.sh_tty(self.ARGS)[1]
        self.assertIn("GH_HOST=github.com gh repo clone", out)
        os.unlink(os.path.join(self.stubs, "gh"))
        out = self.sh(self.ARGS)[1]
        self.assertIn("not the gh that Debian or Ubuntu packages", out)

    def test_account_functions_from_the_environment_do_not_make_the_code_or_the_answer(self):
        # bash imports them: dd(){ printf AAAAAAAA; }; export -f dd   and "pat AAAA" typed ahead was a yes nobody read
        self.add_stub("gh", STUB_GH)
        body = {"dd": "printf AAAAAAAA", "tr": "printf AAAA", "cut": "printf AAAA", "printf": "builtin printf AAAA", "read": "_ans='pat AAAA'", "new_code": "printf AAAA", "[": "return 0", "test": "return 0"}
        for n in ['dd', 'tr', 'cut', 'printf', 'read', '[', 'test', 'unset', 'builtin', 'command', 'compgen', 'echo', 'exit', 'local', 'gh', 'git', 'head', 'say', 'confirm_account', 'new_code', 'break', ':']:
            for mark in (body.get(n, "return 0"), "/usr/bin/env touch '%s/ran'; %s" % (self.tmp, body.get(n, "return 0"))):
                for opts in ([], ["--posix"]):
                    self.env_extra = {"BASH_FUNC_%s%%%%" % n: "() { %s; }" % mark}
                    open(self.log, "w").close()
                    code, out = self.sh_tty(["bash"] + opts + self.ARGS[1:], [lambda c: "no"] * 3, first=b"pat AAAA\n" * 3)
                    if opts and n in ("unset", "exit", "break", ":"):      # bash --posix itself won't start with such a function
                        self.assertNotIn(code, (0, None), n)
                        self.assertNotIn("repo create", self.calls())
                    else:
                        self.stopped(code, out)
                    self.assertFalse(os.path.exists(os.path.join(self.tmp, "ran")), (n, opts))
                    self.assertNotIn("this code: AAAA", out, (n, opts))

    def test_account_functions_are_dropped_and_a_normal_run_still_works(self):
        self.add_stub("gh", STUB_GH)
        self.env_extra = {"BASH_FUNC_dd%%": "() { printf AAAAAAAA; }", "BASH_FUNC_module%%": "() { echo mine; }"}
        for n, how in enumerate((["bash"], ["bash", "--posix"], ["sh"], ["dash"])):
            if shutil.which(how[0]):
                self.env_extra["BASH_FUNC_unset%%"] = "() { :; }" if how == ["bash"] else None
                code, out = self.sh_tty(how + [INSTALL, "--dir", os.path.join(self.home, "f%d" % n)], "pat")
                self.assertEqual(code, 0, (how, out))
                self.reset_remote()

    def test_account_functions_that_cover_for_each_other_are_dropped_too(self):
        # dd makes a known code, and unset, compgen and the rest are functions that would keep it there
        self.add_stub("gh", STUB_GH)
        cover = {n: "return 0" for n in ("unset", "compgen", "builtin", "command", "declare", "set", "exit", "export")}
        cover["dd"] = "printf AAAAAAAA"
        for k in range(2):
            self.env_extra = {"BASH_FUNC_%s%%%%" % n: "() { %s; }" % b for n, b in cover.items()}
            if k:
                e = os.path.join(self.tmp, "bashenv")
                with open(e, "w") as fh:
                    fh.write("".join("%s() { %s; }\n" % x for x in cover.items()))
                self.env_extra = {"BASH_ENV": e}
            open(self.log, "w").close()
            code, out = self.sh_tty(self.ARGS, [lambda c: "no"] * 3, first=b"pat AAAA\n" * 3)
            self.stopped(code, out)
            self.assertNotIn("this code: AAAA", out)

    def test_account_a_function_that_cannot_be_dropped_stops(self):
        self.add_stub("gh", STUB_GH)
        for f in ("dd", "compgen", "module"):
            e = os.path.join(self.tmp, "bashenv")
            with open(e, "w") as fh:
                fh.write("%s() { printf AAAAAAAA; }\nreadonly -f %s\nalias unset=true\nshopt -s expand_aliases\n" % (f, f))
            self.env_extra = {"BASH_ENV": e}
            code, out = self.sh_tty(self.ARGS, [lambda c: "no"] * 3, first=b"pat AAAA\n" * 3)
            self.assertNotEqual(code, 0, f)
            self.assertIn("can't be put aside", out, f)
            self.assertNotIn("repo create", self.calls())

    def test_account_tracing_does_not_show_the_code(self):
        self.add_stub("gh", STUB_GH)
        for how, extra in ((["bash", "-x"], {}), (["bash"], {"SHELLOPTS": "xtrace"}), (["dash", "-x"], {}), (["bash", "--posix", "-x"], {}), (["bash", "-xv"], {})):
            if not shutil.which(how[0]):
                continue
            self.env_extra.update({"SHELLOPTS": None})
            self.env_extra.update(extra)
            log = os.path.join(self.tmp, "trace")
            open(log, "w").close()
            code, out = self.sh_tty([shutil.which(how[0])] + how[1:] + self.ARGS[1:], [lambda c: "no"] * 3, redirect=log)
            c = self.codes(out)
            self.assertEqual(len(c), 3, (how, out))
            with open(log) as fh:
                text = fh.read()
            self.assertIn("STOPPED", text)
            for x in c:
                self.assertNotIn(x, text, how)

    def test_account_a_name_piped_in_is_not_the_person(self):
        self.add_stub("gh", STUB_GH)
        code, out = self.sh_tty(["bash", "-c", 'printf "pat\\npat\\n" | bash "$@"', "x"] + self.ARGS[1:], "")
        self.assertTrue(self.asked)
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
            for part in ("would run: (cd", "gh repo create my-ai-os --private", "4. Rules files", "would copy templates/CLAUDE.md", "5. Your agent program", "6. Health check", "== Next"):
                self.assertIn(part, out)
            self.assertNotIn("repo create", self.calls())
            self.assertFalse(os.path.exists(os.path.join(self.home, "my-ai-os")))

    def test_account_dry_run_says_what_a_real_run_asks(self):
        self.add_stub("gh", STUB_GH)
        self.assertIn("would ask you to type that name and a code before making anything", self.sh(self.ARGS + ["--dry-run"])[1])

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
        if push:
            # what a push to origin would leave behind; origin itself is github.com, and there is no network
            subprocess.run(["git", "push", "-q", self.remote, "main"], cwd=d, check=True)
            subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "main"], cwd=d, check=True)
            subprocess.run(["git", "branch", "-q", "-u", "origin/main"], cwd=d, check=True)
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

    ELSEWHERE = [("config", "remote.origin.pushurl", "https://ghe.company.test/pat/my-ai-os.git"), ("config", "remote.origin.pushurl", "https://github.com/someone/else.git"),
        ("config", "remote.origin.pushurl", "https://github.com/pat/my-ai-os-2.git"), ("config", "remote.origin.pushurl", "/srv/x.git"), ("config", "remote.origin.pushurl", "https://github.com.evil.test/pat/my-ai-os"),
        ("config", "--add", "remote.origin.url", "https://github.com/someone/else.git"), ("config", "url.https://evil.test/.pushInsteadOf", "https://github.com/"),
        ("config", "remote.pushDefault", "other"), ("config", "branch.main.pushRemote", "other"), ("config", "branch.main.pushRemote", "https://github.com/someone/else.git"), ("config", "branch.main.remote", "other")]

    def test_a_repo_that_pushes_somewhere_else_cannot_be_checked(self):
        d = self.green()
        subprocess.run(["git", "remote", "add", "other", "https://github.com/someone/else.git"], cwd=d, check=True)
        with open(os.path.join(d, ".git", "config")) as fh:
            clean = fh.read()
        self.assertEqual(self.doctor(d)[0], 0)
        for c in self.ELSEWHERE:
            with open(os.path.join(d, ".git", "config"), "w") as fh:
                fh.write(clean)
            subprocess.run(["git"] + list(c), cwd=d, check=True)
            for private in ("true", "false"):
                self.env_extra["STUB_GH_PRIVATE"] = private
                open(self.log, "w").close()
                code, out = self.doctor(d)
                self.assertEqual(code, 1, c)
                self.assertIn("[FIX]  this repo is private: origin pushes somewhere else", out, c)
                self.assertNotIn("gh repo edit", out)
                self.assertNotIn("repo view", self.calls())
                self.assertNotIn("[ok]   the repo is backed up", out, c)

    def test_never_backed_up_when_the_address_git_really_uses_is_not_the_repo_on_github(self):
        d = self.green()
        else_ = os.path.join(self.tmp, "elsewhere.git")
        git_init(else_, bare=True)
        with open(os.path.join(d, ".git", "config")) as fh:
            clean = fh.read()
        me = "https://github.com/pat/my-ai-os.git"
        local = [("config", "url.%s.insteadOf" % else_, me), ("config", "url.https://evil.test/.insteadOf", "https://github.com/"), ("config", "remote.origin.url", "https://github.com.evil.test/pat/my-ai-os.git"),
                 ("config", "remote.origin.url", "https://github.com@evil.test/pat/my-ai-os.git"), ("config", "remote.origin.url", else_), ("config", "remote.origin.url", "file://" + else_), ("config", "remote.origin.url", ""),
                 ("config", "remote.origin.url", "ext::sh -c x"), ("config", "remote.origin.url", "pat@github.com:pat/my-ai-os.git"), ("remote", "rename", "origin", "github")]
        for c in local:
            with open(os.path.join(d, ".git", "config"), "w") as fh:
                fh.write(clean)
            subprocess.run(["git"] + list(c), cwd=d, check=True)
            code, out = self.doctor(d)
            self.assertEqual(code, 1, c)
            self.assertIn("[FIX]  the repo is backed up (pushed): origin", out, c)        # said, not crashed past
            self.assertNotIn("Traceback", out, c)
            self.assertNotIn("[ok]   this repo is private", out, c)
            subprocess.run(["git", "remote", "rename", "github", "origin"], cwd=d, stderr=subprocess.DEVNULL)
        with open(os.path.join(d, ".git", "config"), "w") as fh:
            fh.write(clean)
        for c in (("config", "remote.origin.url", "https://github.com.evil.test/pat/my-ai-os.git"), ("config", "remote.origin.pushurl", me)):      # only where it's fetched from is wrong
            subprocess.run(["git"] + list(c), cwd=d, check=True)
        self.assertIn("[FIX]  the repo is backed up (pushed): origin", self.doctor(d)[1])
        for key, val in (("url.%s.insteadOf" % else_, me), ("url.https://evil.test/.insteadOf", "https://github.com/"), ("url.https://evil.test/.pushInsteadOf", "https://github.com/")):
            with open(os.path.join(d, ".git", "config"), "w") as fh:
                fh.write(clean)
            g = os.path.join(self.tmp, "globalconfig")
            open(g, "w").close()
            subprocess.run(["git", "config", "--file", g, key, val], check=True)
            self.env_extra["GIT_CONFIG_GLOBAL"] = g
            code, out = self.doctor(d)
            self.assertEqual(code, 1, key)
            self.assertIn("[FIX]  the repo is backed up (pushed): origin", out, key)
        self.env_extra.pop("GIT_CONFIG_GLOBAL")
        self.assertIn("[ok]   the repo is backed up", self.doctor(d)[1])

    def test_the_branchs_own_push_remote_decides_and_what_it_follows_counts_too(self):
        d = self.green()
        g = lambda *a: subprocess.run(["git"] + list(a), cwd=d, check=True)
        g("remote", "add", "other", "https://github.com/someone/else.git")
        g("config", "branch.main.pushRemote", "origin")
        g("config", "remote.pushDefault", "other")
        self.assertIn("[ok]   this repo is private", self.doctor(d)[1])
        g("config", "branch.main.remote", "other")
        out = self.doctor(d)[1]
        self.assertIn("origin pushes somewhere else", out)
        self.assertNotIn("[ok]   the repo is backed up", out)

    def test_a_push_address_that_is_the_same_repo_is_fine(self):
        d = self.green()
        for c in (("config", "remote.origin.pushurl", "git@github.com:pat/my-ai-os.git"), ("config", "remote.origin.pushurl", "https://github.com/Pat/My-AI-OS"),
                  ("config", "branch.main.pushRemote", "origin"), ("config", "remote.pushDefault", "origin"), ("checkout", "-q", "--detach")):
            subprocess.run(["git"] + list(c), cwd=d, check=True)
            out = self.doctor(d)[1]
            self.assertIn("[ok]   this repo is private", out, c)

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
