"""macOS-portability tests. macOS itself is UNTESTED on a real Mac: these run on Linux and
check the things that can be checked there (no bash 4 / GNU-only syntax, POSIX-mode runs,
and a pretend Mac made with a stub `uname`). See docs/macos-notes.md.

Run: tools/run-tests
"""
import importlib.machinery
import importlib.util
import os
import re
import shutil
import subprocess
import unittest

from test_install_and_doctor import Base, DOCTOR, INSTALL, ROOT, STUB_GH, DoctorHelpers, write_exe

SCRIPTS = [INSTALL, os.path.join(ROOT, "tests", "two_installs.sh"),
           os.path.join(ROOT, "tests", "stubs", "gh")]
# bash 4+ only, or not in POSIX sh, or GNU-only flags. macOS has bash 3.2 and BSD tools.
BANNED = [
    (r"\[\[", "[[ is not POSIX"),
    (r"declare\s+-[A-Za-z]*A", "associative arrays need bash 4"),
    (r"\b(mapfile|readarray|coproc)\b", "bash 4 builtin"),
    (r"\$\{[A-Za-z_0-9]+(,,|\^\^|@[QEPAa])", "bash 4+ expansion"),
    (r"&>>|\|&|;;&|;&", "bash 4 operator"),
    (r"\bsed\s+(-[a-zA-Z]*i|--in-place|-r\b|-E\b.*\\[+?|])", "GNU-only sed form"),
    (r"\bgrep\s+(-[a-zA-Z]*P|--perl)", "grep -P is GNU only"),
    (r"\breadlink\s+-f", "readlink -f is not on older macOS"),
    (r"\bdate\s+(-d|--date)", "date -d is GNU only"),
    (r"\bstat\s+-c", "stat -c is GNU only (BSD uses -f)"),
    (r"\bxargs\s+-r", "xargs -r is GNU only"),
    (r"-printf\b", "find -printf is GNU only"),
    (r"\bmktemp\s+--", "mktemp long options are GNU only"),
    (r"\bcp\s+-[a-zA-Z]*a\b", "cp -a differs on BSD"),
    (r"\b(timeout|flock|realpath|tac|seq\s+-s|shuf)\s", "not on stock macOS"),
    (r"git\s+init[^\n]*\s-b\b", "git init -b needs git 2.28"),
]


def code_lines(path):
    with open(path) as fh:
        return [l for l in fh if not l.lstrip().startswith("#")]


class StaticPortability(unittest.TestCase):
    def test_no_bash4_or_gnu_only_syntax_in_scripts(self):
        for path in SCRIPTS:
            text = "".join(code_lines(path))
            for rx, why in BANNED:
                self.assertIsNone(re.search(rx, text), "%s: %s (%s)" % (os.path.basename(path), why, rx))

    def test_doctor_only_runs_git_gh_and_the_harness_commands(self):
        text = "".join(code_lines(DOCTOR))
        for tool in ("sed", "grep", "date", "stat", "readlink", "find", "mktemp", "awk", "xargs"):
            self.assertIsNone(re.search(r'run\(\s*\[\s*"%s"' % tool, text), tool)
        self.assertNotRegex(text, r"shell\s*=\s*True")

    def test_doctor_has_no_python_newer_than_3_7(self):
        text = "".join(code_lines(DOCTOR))
        self.assertNotRegex(text, r"\bmatch\s+\w+:|:=|\bremovesuffix\b|\bremoveprefix\b|\bzip\([^)]*strict")

    def test_help_prints_only_the_header(self):
        p = subprocess.run(["bash", INSTALL, "--help"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("--dry-run", p.stdout)
        self.assertNotIn("DRY=0", p.stdout)


class PosixModes(Base):
    """The installer must work when run by sh (macOS /bin/sh is bash 3.2 in POSIX mode)."""

    def run_with(self, shell_args):
        self.add_stub("gh", STUB_GH)
        return self.sh(shell_args + [INSTALL, "--dry-run", "--dir", os.path.join(self.home, "x")])

    def test_dry_run_under_bash_posix_mode(self):
        code, out = self.run_with(["bash", "--posix"])
        self.assertEqual(code, 0, out)
        self.assertIn("would run:", out)

    @unittest.skipUnless(shutil.which("dash"), "dash not installed")
    def test_dry_run_under_dash(self):
        os.symlink(shutil.which("dash"), os.path.join(self.core, "dash"))
        code, out = self.run_with(["dash"])
        self.assertEqual(code, 0, out)
        self.assertIn("would run:", out)

    @unittest.skipUnless(shutil.which("dash"), "dash not installed")
    def test_real_run_under_dash_matches_bash(self):
        os.symlink(shutil.which("dash"), os.path.join(self.core, "dash"))
        self.add_stub("gh", STUB_GH)
        code, out = self.sh_tty(["dash", INSTALL, "--dir", os.path.join(self.home, "x")])
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.home, "x", "CLAUDE.md")))

    @unittest.skipUnless(shutil.which("shellcheck"), "shellcheck not installed")
    def test_shellcheck_posix_sh_is_clean(self):
        p = subprocess.run(["shellcheck", "-s", "sh", INSTALL], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)


class PretendMac(Base):
    """A stub `uname` that says Darwin. Not a real Mac: it only proves our own branches."""

    def setUp(self):
        super().setUp()
        self.add_stub("uname", '#!/bin/sh\n[ "$1" = "-s" ] && echo Darwin || echo Darwin\n')
        self.add_stub("gh", STUB_GH)
        self.extra = os.path.join(self.tmp, "optbrew", "bin")
        os.makedirs(self.extra)

    def install(self, *a):
        return self.sh_tty(["bash", INSTALL, "--dir", os.path.join(self.home, "my-ai-os"), *a])

    def test_platform_line_says_macos(self):
        self.assertIn("Computer: macOS", self.install("--dry-run")[1])

    def test_git_shim_that_fails_is_not_treated_as_installed(self):
        self.add_stub("git", '#!/bin/sh\necho "xcode-select: note: no developer tools were found" >&2\nexit 1\n')
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("found but not working", out)
        self.assertIn("xcode-select --install", out)
        self.assertNotIn("repo create", self.calls())

    def test_gh_in_homebrew_folder_off_path_is_found(self):
        shutil.move(os.path.join(self.stubs, "gh"), os.path.join(self.extra, "gh"))
        self.env_extra["AIOS_EXTRA_PATH"] = self.extra
        code, out = self.install("--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("gh:  found", out)
        self.assertIn("Also looking in: " + self.extra, out)
        self.assertIn("~/.zprofile", out)

    def test_gh_missing_on_mac_mentions_homebrew_and_zprofile(self):
        os.remove(os.path.join(self.stubs, "gh"))
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("brew install gh", out)
        self.assertIn("https://brew.sh", out)
        self.assertIn("~/.zprofile", out)

    def test_default_list_includes_dot_local_bin_for_the_harness(self):
        self.env_extra["AIOS_EXTRA_PATH"] = None
        lb = os.path.join(self.home, ".local", "bin")
        os.makedirs(lb)
        write_exe(os.path.join(lb, "claude"), '#!/bin/sh\necho "claude 9.9.9 (stub)"\n')
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("claude: found", out)
        self.assertIn("export PATH=", out)

    def test_same_layout_on_linux_is_not_searched(self):
        os.remove(os.path.join(self.stubs, "uname"))
        self.env_extra["AIOS_EXTRA_PATH"] = None
        lb = os.path.join(self.home, ".local", "bin")
        os.makedirs(lb)
        write_exe(os.path.join(lb, "claude"), '#!/bin/sh\necho "claude 9.9.9 (stub)"\n')
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("claude: not found", out)
        self.assertNotIn("Also looking in", out)

    def test_doctor_run_without_exec_bit_still_runs_via_python(self):
        self.assertEqual(self.install()[0], 0)
        doc = os.path.join(self.home, "my-ai-os", "tools", "aios-doctor")
        os.chmod(doc, 0o644)
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("aios-doctor: checking my-ai-os", out)

    def test_python_too_old_or_shim_failing_stops_before_the_doctor(self):
        self.add_stub("python3", "#!/bin/sh\nexit 1\n")
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("python3 3.7 or newer", out)
        self.assertNotIn("aios-doctor: checking", out)


class DoctorMac(DoctorHelpers):
    def test_harness_in_dot_local_bin_is_found_with_a_path_hint(self):
        d = self.green()
        os.remove(os.path.join(self.stubs, "claude"))
        extra = os.path.join(self.tmp, "dotlocal")
        os.makedirs(extra)
        write_exe(os.path.join(extra, "claude"), '#!/bin/sh\necho "claude 9.9.9 (stub)"\n')
        self.env_extra["AIOS_EXTRA_PATH"] = extra
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("Claude Code 9.9.9", out)
        self.assertIn("~/.zprofile", out)

    def test_harness_off_path_is_not_found_without_the_extra_folder(self):
        d = self.green()
        os.remove(os.path.join(self.stubs, "claude"))
        self.assertIn("none of claude", self.doctor(d)[1])

    def test_gh_in_extra_folder_is_found(self):
        d = self.green()
        extra = os.path.join(self.tmp, "brew")
        os.makedirs(extra)
        shutil.move(os.path.join(self.stubs, "gh"), os.path.join(extra, "gh"))
        self.env_extra["AIOS_EXTRA_PATH"] = extra
        code, out = self.doctor(d)
        self.assertEqual(code, 0, out)
        self.assertIn("GitHub is signed in", out)

    def test_git_that_fails_to_run_is_reported_missing(self):
        self.add_stub("git", "#!/bin/sh\nexit 1\n")
        code, out = self.doctor(self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("git was not found", out)
        self.assertIn("xcode-select --install", out)


class DoctorUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loader = importlib.machinery.SourceFileLoader("aios_doctor", DOCTOR)
        spec = importlib.util.spec_from_loader("aios_doctor", loader)
        cls.mod = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.mod)

    def test_python_guard(self):
        self.assertFalse(self.mod.python_ok((3, 6, 9)))
        self.assertFalse(self.mod.python_ok((2, 7, 18)))
        self.assertTrue(self.mod.python_ok((3, 7, 0)))
        self.assertTrue(self.mod.python_ok((3, 9, 6)))

    def test_extend_path_darwin_default_and_linux_noop(self):
        home = os.environ.get("HOME", "")
        env = {"PATH": "/usr/bin"}
        self.assertEqual(self.mod.extend_path(env, "linux"), [])
        self.assertEqual(env["PATH"], "/usr/bin")
        added = self.mod.extend_path(env, "darwin")   # only folders that exist here
        for p in added:
            self.assertTrue(os.path.isdir(p))
            self.assertTrue(env["PATH"].endswith(p) or (os.pathsep + p) in env["PATH"])
        self.assertTrue(env["PATH"].startswith("/usr/bin"))

    def test_extend_path_override_empty_adds_nothing(self):
        env = {"PATH": "/usr/bin", "AIOS_EXTRA_PATH": ""}
        self.assertEqual(self.mod.extend_path(env, "darwin"), [])

    def test_extend_path_skips_missing_and_duplicates(self):
        env = {"PATH": "/usr/bin", "AIOS_EXTRA_PATH": "/usr/bin:/nonexistent-aios-dir:/tmp"}
        self.assertEqual(self.mod.extend_path(env, "linux"), ["/tmp"])


if __name__ == "__main__":
    unittest.main()
