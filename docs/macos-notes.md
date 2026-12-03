# macOS notes for install.sh and aios-doctor

**Status: macOS is untested on a real Mac.** This page comes from reading the scripts, plus tests that run on Linux
(a stub `uname` that says Darwin, `bash --posix`, `dash`, `shellcheck -s sh`, and a scan for bash 4 / GNU-only syntax).
Nothing here has been run on macOS. Every "fix" below is untested on a real Mac too. Written 2026-11-28.
Commands marked *(from memory)* name a vendor or Homebrew package and were not checked (no web access when this was written).

Files read: `install.sh`, `tools/aios-doctor`, `tests/` (all three test files, the `gh` stub, `two_installs.sh`),
`GETTING-STARTED.md`, `docs/install-test.md`. Line numbers are those of `install.sh` before this change.

## Summary

22 issues found, 12 fixed, 10 left (each says why). Fixed ones are covered by `tests/test_macos_portability.py`
(24 tests; the whole suite was 60 tests then, all passing on Linux (run `tools/run-tests` for today's count)).

| # | Where | Status |
|---|---|---|
| 1 | install.sh `--help` prints a stray `DRY=0` (all systems) | fixed |
| 2 | install.sh `command -v git` is true for Apple's shim even with no tools | fixed |
| 3 | install.sh `command -v python3`: same shim, and Python may be older than 3.7 | fixed |
| 4 | install.sh: Homebrew not on PATH (Apple silicon `/opt/homebrew`, Intel `/usr/local`) | fixed |
| 5 | install.sh: harness installed to `~/.local/bin`, not on PATH in zsh | fixed |
| 6 | install.sh runs the doctor only if it has the exec bit (ZIP download loses it) | fixed |
| 7 | doctor: no guard for Python older than 3.7 | fixed |
| 8 | doctor: same PATH problem for `gh` and the harness | fixed |
| 9 | doctor: `git ls-remote` could trigger a credential-helper pop-up | fixed |
| 10 | tests: `git init -b main` needs git 2.28 (old Mac Command Line Tools git lacks it) | fixed |
| 11 | `two_installs.sh`: hard-coded `/tmp` instead of `$TMPDIR` | fixed |
| 12 | GETTING-STARTED.md claimed "macOS or Linux" with no "untested" mark | fixed |
| 13 | The harness's official install command (npm needs Node; vendor installer) | left |
| 14 | launchd instead of systemd (autostart, timers) | left |
| 15 | zsh is the default shell; PATH belongs in `~/.zprofile` (we print the line, never edit dotfiles) | left |
| 16 | Default folder inside an iCloud-synced place (Desktop, Documents) | left |
| 17 | Case-insensitive APFS and `CLAUDE.md` / `claude.md` | left |
| 18 | Tests symlink Apple's `/usr/bin` shims into a minimal PATH | left |
| 19 | `sudo apt install git` is printed on a Mac too | left |
| 20 | Docs name systemd tools (`connectors.md`, `docs/live-facts.md`) | left |
| 21 | Installing `bw` / `op` (password manager CLIs) on a Mac | left |
| 22 | Doctor's fix lines for git / gh do not mention Homebrew | left |

## Checked and found fine (no change needed)

- **bash 3.2.** `install.sh` uses no arrays, no `[[`, no `${x,,}`, no `mapfile`, no `|&`, no `declare -A`. It passes
  `shellcheck -s sh` and runs the same under `dash` and `bash --posix`, so macOS's `/bin/bash` 3.2 and `/bin/sh` are fine.
  `#!/usr/bin/env bash` picks `/bin/bash` (3.2) or Homebrew's bash 5, whichever is first; both work.
  A test now fails if bash 4 or GNU-only syntax is added.
- **BSD vs GNU tools.** The scripts use only `uname -s`, `dirname`, `basename`, `ls -A`, `mkdir -p`, `rmdir`, `cp`,
  `cat`, `head -n 1`, `cut -c`, `sed -n 'N,Mp'`, `sed 's/^# \{0,1\}//'`, `grep -qi`, `grep -c`, `tr`, `mv`, `rm`. All behave
  the same in BSD. They use none of: `sed -i`, `grep -P`, `readlink -f`, `date -d`, `stat -c`, `xargs -r`, `find -printf`,
  `mktemp --`, `timeout`, `flock`, `realpath`. (`mktemp -d dir/name.XXXXXX` is fine on BSD.) The doctor runs only
  `git`, `gh` and the harness / password-manager `--version`.
- **`/proc/version`** (line 54) is only read on Linux (guarded by the `Linux)` branch and `-r`).
- **Apple Git's version string** ("git version 2.39.5 (Apple Git-154)") parses with the doctor's `\d+(\.\d+)+`.
- **Python features.** The doctor uses nothing newer than 3.7 (`capture_output`, `text=`, `re.fullmatch`); the Command
  Line Tools' `python3` is 3.9 *(from memory)*.
- **`GIT_ASKPASS="true"`** works because `/usr/bin/true` exists on macOS.

## Issues found

### 1. `--help` printed a stray line (all systems) - fixed
`install.sh` line 35: `-h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;`
Line 19 is `DRY=0`, so help ended with it. Not macOS-specific; found while checking the `sed` pipeline.
Fix: `sed -n '2,17p'`. Test: `test_help_prints_only_the_header`.

### 2. Apple's `git` shim - fixed
Line 65: `if command -v git >/dev/null 2>&1; then`
**Risk:** on a Mac with no Xcode Command Line Tools, `/usr/bin/git` exists, so this passes, but running it opens an
install pop-up and exits non-zero. The script would go on and fail later at `gh repo create` or in the doctor.
**Fix:** run it: `git --version >/dev/null 2>&1`; if it exists but fails, say "found but not working (on a Mac this
means the Command Line Tools are not installed yet)" and print the existing `xcode-select --install` line.
Alternative for people who use Homebrew: `brew install git` *(from memory)*. Test: `test_git_shim_that_fails_is_not_treated_as_installed`.

### 3. Apple's `python3` shim, and old Pythons - fixed
Line 164: `elif ! command -v python3 >/dev/null 2>&1; then`
**Risk:** same shim trick as git; and a Python older than 3.7 passes this check but the doctor crashes in
`subprocess.run(capture_output=...)`.
**Fix:** `python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 7) else 1)'`; the message names
`xcode-select --install` or `brew install python`. Test: `test_python_too_old_or_shim_failing_stops_before_the_doctor`.

### 4. Homebrew paths: Apple silicon vs Intel - fixed
Line 72 `command -v gh` and line 76 `brew install gh`.
**Risk:** Homebrew lives in `/opt/homebrew` on Apple silicon and `/usr/local` on Intel. A fresh Terminal only has it on
PATH if `~/.zprofile` contains `eval "$(/opt/homebrew/bin/brew shellenv)"` (Intel: `/usr/local/bin/brew`), which
Homebrew's installer asks the person to add. People who skip that step get "gh: NOT FOUND" right after installing it.
**Fix:** on Darwin only, after `uname`, append `/opt/homebrew/bin`, `/usr/local/bin` and `$HOME/.local/bin` to PATH for
this run if they exist (appended last, so system tools are never shadowed), say so, and at the end print the
`~/.zprofile` line to make it permanent. If `gh` is still missing, also print the https://brew.sh pointer. The script
never edits dotfiles. `AIOS_EXTRA_PATH` (colon separated; empty = nothing) overrides the list on any system and is what
the tests use, so a Mac that has Homebrew cannot leak into them. Linux adds nothing.
Tests: `test_gh_in_homebrew_folder_off_path_is_found`, `test_gh_missing_on_mac_mentions_homebrew_and_zprofile`,
`test_same_layout_on_linux_is_not_searched`.

### 5. The harness's official install lands in `~/.local/bin` - fixed (detection); see #13 for the install itself
Line 146: `elif command -v "$CMD" >/dev/null 2>&1; then`
**Risk:** a vendor installer that puts the binary in `~/.local/bin` leaves it off PATH in a default zsh
(`~/.local/bin` is not in macOS's default PATH), so the script and the doctor say "not found" for a tool that is installed.
**Fix:** the same extra-folder list as #4; the doctor adds "[not on your PATH yet: add export PATH=... to ~/.zprofile]"
to its OK line. Tests: `test_default_list_includes_dot_local_bin_for_the_harness`,
`test_harness_in_dot_local_bin_is_found_with_a_path_hint`.

### 6. The doctor needed the exec bit - fixed
Lines 158-159: `[ -x "$DIR/tools/aios-doctor" ] && DOCTOR=...` and line 167: `"$DOCTOR" --dir "$DIR"`
**Risk:** "Download ZIP" (and some Finder / archive tools) drop the executable bit, so the doctor is "not found".
Quarantine flags on browser-downloaded files do not stop `bash script` or `python3 script`.
**Fix:** test with `-f`, run with `python3 "$DOCTOR"`; the printed re-run command says `python3 ...` too.
Test: `test_doctor_run_without_exec_bit_still_runs_via_python`.

### 7. Doctor on an old Python - fixed
`tools/aios-doctor` imports and then calls `subprocess.run(..., capture_output=True, text=True)` (3.7+).
**Fix:** a guard at the top exits 2 with a plain message (`xcode-select --install` or `brew install python`) on Python < 3.7.
Test: `DoctorUnits.test_python_guard`.

### 8. Doctor PATH for `gh` and the harness - fixed
`shutil.which("gh")` in `gh_signed_in`, `shutil.which(cmd)` in `check_harness`.
Same as #4 / #5. **Fix:** `extend_path()` (macOS by default, or `AIOS_EXTRA_PATH`) appends the folders once in `main()`;
`shutil.which` and `subprocess` then see them. Tests: `test_gh_in_extra_folder_is_found`,
`test_extend_path_darwin_default_and_linux_noop`, `test_extend_path_override_empty_adds_nothing`,
`test_extend_path_skips_missing_and_duplicates`.

### 9. Credential pop-ups from `git ls-remote` - fixed
`check_version`: `env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true", SSH_ASKPASS="true")`
**Risk:** macOS git often has `osxkeychain` or Git Credential Manager configured; GCM can open a browser or dialog.
**Fix:** add `GCM_INTERACTIVE="never"`. No effect where GCM is not installed (Linux). Not testable without GCM.

### 10. `git init -b main` in the tests - fixed
`tests/test_install_and_doctor.py` (three places), `tests/two_installs.sh` (two), `tests/stubs/gh` (one).
**Risk:** `-b` needs git 2.28. Command Line Tools on older macOS ship older git, so the suite would fail to set up.
**Fix:** `git init` then `git symbolic-ref HEAD refs/heads/main` (helper `git_init`). Test: the banned-syntax scan.

### 11. `mktemp -d /tmp/...` in `two_installs.sh` - fixed
macOS keeps per-user temp in `$TMPDIR` (`/var/folders/...`, `/tmp` is a symlink to `/private/tmp`). `/tmp` works but is
not where tools expect it. **Fix:** `mktemp -d "${TMPDIR:-/tmp}/aios-two-installs.XXXXXX"` (BSD and GNU both accept it).

### 12. Unmarked macOS claim - fixed
`GETTING-STARTED.md`: "(macOS or Linux; Windows through WSL, untested)". **Fix:** now says macOS has not been tested on a
real Mac and points here. `docs/install-test.md` and the installer's "Computer:" line say the same.

## Issues left, with the fix to try on a real Mac

### 13. The harness's official install
Line 137: `INSTALL="see https://code.claude.com/docs for the current official install command (for example: npm install -g @anthropic-ai/claude-code)"`
(codex and gemini lines are `npm install -g ...`).
**Risk:** a Mac has no Node by default, so `npm` is not found; the vendors' own installers (a `curl ... | bash` line, or a
Homebrew cask *(from memory, unverified)*) may be what the vendor now recommends. The installer deliberately never pipes a
download into a shell, so it only prints text.
**Fix to try:** on a Mac, read the vendor page, then pick one: the vendor's script (download first, read, run), `brew install --cask ...`,
or `brew install node` then the npm line. Update the printed text with what actually worked, with a date. Not changed
here because it cannot be checked without the web or a Mac.

### 14. launchd instead of systemd
`GETTING-STARTED.md`: "Setting it to come back by itself after a restart is a recipe that's coming"; `connectors.md`
line 18 names systemd; `docs/live-facts.md` line 12 shows `systemctl list-timers`. Neither script uses systemd, so
install and doctor are unaffected. For the coming recipe: macOS uses launchd. A per-user job is a plist in
`~/Library/LaunchAgents/<label>.plist` with `Label`, `ProgramArguments`, and `RunAtLoad` (start at login) or
`StartCalendarInterval` (timer), loaded with `launchctl bootstrap gui/$(id -u) <plist>` *(from memory, untested)*. Also:
a laptop asleep at 02:00 does not run its job; launchd runs a missed calendar job on wake, cron does not.
LaunchAgents run with a minimal PATH, so use absolute paths (`/opt/homebrew/bin/gh`).

### 15. zsh is the default shell; PATH goes in `~/.zprofile`
GETTING-STARTED says `bash install.sh`, so the script itself always runs in bash. What differs is the person's own shell:
`~/.zprofile` is read by login shells (Terminal's windows are login shells), `~/.zshrc` by interactive ones; `~/.bashrc`
and `~/.bash_profile` are not read by zsh. Anything the person must add to PATH (Homebrew, `~/.local/bin`) goes in `~/.zprofile`.
The installer prints the line and never edits dotfiles (by design: "never asks for or stores" anything). `./install.sh`
after `curl -o` fails with "permission denied" because curl does not set the exec bit; the doc's `bash install.sh` is right.
Also: zsh does not expand `~` after `--dir=`; use `--dir ~/x` or a full path. Left as documentation.

### 16. Folder inside iCloud Drive
Default `$HOME/my-ai-os` is fine. If someone passes `--dir ~/Documents/x` or `~/Desktop/x` with "Desktop & Documents in
iCloud" on, `.git` is synced by iCloud, which can corrupt a repo or create "file 2" copies. **Fix to try:** warn when
`--dir` is under `~/Documents`, `~/Desktop` or `~/Library/Mobile Documents` on Darwin. Left because the path test cannot be
verified without a Mac.

### 17. Case-insensitive file system
APFS is case-insensitive by default. `os.path.isfile("CLAUDE.md")` is true for `claude.md`, and git on the Mac can
disagree with Linux about two files differing only in case. The template has no such pairs. Low risk; no change.

### 18. Tests under a minimal PATH on a Mac
`tests/test_install_and_doctor.py` and `two_installs.sh` symlink `git`, `python3` (and `sh`, `ls`, ...) into a tiny PATH.
On a Mac `/usr/bin/git` and `/usr/bin/python3` are shims that find the real tool through `xcrun`; a symlink with the same
name should still work, but this is the likeliest place for the suite to fail on a Mac. **Fix to try:** if a test fails
with "xcrun: error", add `xcrun` to `CORE_TOOLS` or use Homebrew's `git` and `python3` for the run.

### 19. `sudo apt install git` is shown on a Mac
Line 69 prints both the macOS and Debian instructions on every system. Harmless (the script never runs it) and a test
checks both strings. Left.

### 20. Docs name systemd tools
`connectors.md` line 18 ("Python, systemd, tmux, nftables | Your distribution's package manager"). On a Mac read this as
`brew install python tmux`; there is no systemd (see #14) and the firewall is `pf`. Left as documentation.

### 21. Password manager CLIs on a Mac
The doctor looks for `bw` and `op`, only as an optional note, with the fix "follow connectors.md". Homebrew has formulas for
them (`brew install bitwarden-cli`; `brew install --cask 1password-cli`) *(from memory, unverified)*. Left.

### 22. Doctor fix lines do not mention Homebrew
`check_git`: "install git (macOS: xcode-select --install; Debian/Ubuntu: sudo apt install git)."; `check_github`:
"install it from https://cli.github.com, then run: gh auth login --hostname github.com --web --git-protocol https". Text only. Left so the Linux output is unchanged.

## What a real Mac run should record

1. `bash install.sh --dry-run`, then a real run, on a clean Mac with the Command Line Tools only (no Homebrew), and again
   with Homebrew on Apple silicon and Intel; note which "NEEDS YOU" lines appear and whether they are right.
2. `tools/run-tests` and `bash tests/two_installs.sh` (see #18).
3. Whether `gh auth login` and `gh repo create --template --clone` work from the Terminal with the keychain.
4. Put the date and macOS version in `docs/install-test.md`, then change "untested" to "tested" there.
