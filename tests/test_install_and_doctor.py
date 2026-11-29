"""Tests for install.sh and tools/aios-doctor, using stub gh / claude on PATH.

No network, no real sign-in, no real GitHub. Run: tools/run-tests
"""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(ROOT, "install.sh")
DOCTOR = os.path.join(ROOT, "tools", "aios-doctor")
CORE_TOOLS = ["bash", "sh", "env", "python3", "uname", "dirname", "basename", "ls", "mkdir",
              "rmdir", "cp", "cat", "grep", "sed", "head", "cut", "rm", "true", "mv", "tr"]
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
                           text=True, stdin=subprocess.DEVNULL, timeout=120)
        return p.returncode, p.stdout + p.stderr


class InstallTests(Base):
    def install(self, *extra):
        return self.sh(["bash", INSTALL, "--dir", os.path.join(self.home, "my-ai-os"), *extra])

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
        self.assertIn("gh repo create my-ai-os --private --template Built-Simple/ai-os --clone", self.calls())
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
        subprocess.run(["git", "remote", "add", "origin", self.remote], cwd=d, check=True)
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

    def test_public_repo_fails(self):
        d = self.green()
        self.env_extra["STUB_GH_PRIVATE"] = "false"
        code, out = self.doctor(d)
        self.assertEqual(code, 1)
        self.assertIn("PUBLIC", out)
        self.assertIn("gh repo edit --visibility private", out)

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
