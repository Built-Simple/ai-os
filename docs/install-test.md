# Install test: two installs in a row (2026-11-28)

**What was tested:** `install.sh` (dry run, real run, and a re-run) and `tools/aios-doctor`, twice in a row, each time in
a fresh temporary HOME on a Linux machine, by `tests/two_installs.sh`. **What was stubbed:** `gh` (a stand-in that logs
every call, creates the repo from this template into a local folder and pushes to a local bare repo) and `claude` (a
stand-in that prints a version). Real `git` and real Python ran. Dummy data only. No sign-in of any kind, and no network:
the doctor's release check was pointed at a local repo.

**What this does NOT prove:** that the real `gh repo create --template` works against GitHub (that needs a signed-in
account and a public template), that the vendors' real installers work, or anything on macOS or native Windows.

| Platform | Status |
|---|---|
| Linux (Debian-based, bash 5, Python 3.11, git 2.39), stubbed `gh` and harness | **Tested, 2 of 2 installs pass** |
| macOS | **Untested on a real Mac.** Only a pretend Mac (a stub `uname`) and POSIX-mode runs on Linux; see `macos-notes.md` |
| Windows through WSL | **Untested** |
| Native Windows | **Untested, not supported** |

## Results

| Step | Install 1 | Install 2 |
|---|---|---|
| `install.sh --dry-run` changes nothing (exit 0, no folder created) | pass | pass |
| `install.sh` real run: private repo created once, `CLAUDE.md` and `AGENTS.md` copied from the templates (exit 0) | pass | pass |
| Doctor right after install says what is left: "blanks like <OWNER> are still in CLAUDE.md (11 blanks left), AGENTS.md (4 blanks left)" | pass | pass |
| `install.sh` run again: "Using the existing repo", files "left alone", no second repo created | pass | pass |
| After the rules are filled in and pushed: doctor exits 0, "All required checks passed" (one optional note: no password-manager CLI) | pass | pass |

Command: `bash tests/two_installs.sh`. Last line of the run: `TWO INSTALLS: PASS`.

## The doctor's output after the rules were filled in and pushed (both installs, identical)

```
[ok]   git is installed: 2.39.5
[ok]   GitHub is signed in
[ok]   this repo is private
[ok]   rules file is filled in: CLAUDE.md, AGENTS.md
[ok]   an AI harness is installed: Claude Code 9.9.9
[note] a password manager CLI is available: no Bitwarden (bw) or 1Password (op) CLI found. Optional, ...
       fix: follow connectors.md (Bitwarden has a free plan), then read lessons/04.
[ok]   the repo is backed up (pushed)
[ok]   template version: 0.1.0, up to date

All required checks passed. (1 optional note(s) above.)
```

(`Claude Code 9.9.9` is the stand-in's version, not a real release.)

## The account question (2026-11-30)

`install.sh` now shows the GitHub account and asks, at the person's own terminal, before it makes the repo. `tests/two_installs.sh` gives it a
terminal and types the stand-in account's name: both installs pass. Still stand-ins only: no real GitHub account, no Mac.

## Unit tests

`python3 tools/run-tests` runs every suite and prints the counts. (Keep HOME and TMPDIR outside the checkout: the tests copy the whole folder.) They use stand-ins: untested on a real Mac and with a real GitHub account.

## Still to do before this page can say "tested"

1. One real run on a clean Mac and one on a clean Linux machine with a real GitHub account, once the template is public.
2. One real run through WSL.
3. Record each result here with its date.
