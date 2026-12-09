#!/usr/bin/env bash
# Your AI Business installer. Safe to re-run. Use --dry-run to see what it would do.
#
# What it does: checks git and the GitHub CLI, makes (or reuses) your private
# repo from the template, copies the rules templates into place if they are not
# there yet, prints the official install command for your agent program, and ends
# by running aios-doctor.
#
# What it never does: ask for or store a password or token, run sudo, or pipe a
# download into a shell. You sign in yourself, when it tells you to. Before it makes
# your repo it shows which GitHub account is signed in and stops unless you say it's yours.
#
# Usage: bash install.sh [--dry-run] [--dir PATH] [--harness NAME] [--template OWNER/REPO]
#   --dir PATH        where your repo lives (default: $HOME/my-ai-os). An existing
#                     git repo there is reused; an empty or missing folder is created.
#   --harness NAME    claude (default), codex, gemini, opencode, goose or none
#   --template X      the template to copy (default: Built-Simple/ai-os)
#   --dry-run         change nothing; say what would happen

# bash takes functions from its environment, and one called dd, printf or read would do the work here in their place (it
# could make the account question's code a known one). Drop them all before anything else. In posix mode nothing can stand
# in front of unset; the backslash keeps an alias out. One that can't be dropped: stop. (dash takes none.)
# shellcheck disable=SC3028,SC3044  # only bash gets in here
case "${BASH_VERSION:-}" in ?*)
  case ":${SHELLOPTS:-}:" in *:posix:*) _posix=1 ;; *) _posix="" ;; esac
  POSIXLY_CORRECT=1
  _why="STOPPED. A function in this terminal's environment can't be put aside. Nothing was made. Open a new terminal and run this again"
  \unset _none
  \unset -f compgen 2>/dev/null || : "${_none:?$_why}"
  for _f in $(\compgen -A function); do \unset -f "$_f" 2>/dev/null || : "${_none:?$_why}"; done
  case "$_posix" in "") \unset POSIXLY_CORRECT ;; esac
  \unset _posix _why _f ;;
esac

# gh talks to whatever GH_HOST names (a company GitHub, say). Everything here is about github.com.
GH_HOST=github.com; export GH_HOST
SIGNED=0

DRY=0
DIR="${HOME:-.}/my-ai-os"
HARNESS="claude"
TEMPLATE="Built-Simple/ai-os"
SELF_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"

say()  { printf '%s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
need() { say "   NEEDS YOU: $*"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --dir) shift; DIR="${1:-}" ;;
    --harness) shift; HARNESS="${1:-}" ;;
    --template) shift; TEMPLATE="${1:-}" ;;
    -h|--help) sed -n -e 1d -e '/^#/!q' -e 's/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) say "Unknown option: $1 (try --help)"; exit 2 ;;
  esac
  shift
done

case "$HARNESS" in
  claude|codex|gemini|opencode|goose|none) ;;
  *) say "Unknown harness '$HARNESS'. Pick claude, codex, gemini, opencode, goose or none."; exit 2 ;;
esac
[ -n "$DIR" ] || { say "--dir needs a folder."; exit 2; }

[ "$DRY" = 1 ] && say "DRY RUN: nothing will be changed."

OS="$(uname -s 2>/dev/null)"
case "$OS" in
  Darwin) PLATFORM="macOS - untested on a real Mac" ;;
  Linux)
    PLATFORM="Linux"
    if [ -r /proc/version ] && grep -qi microsoft /proc/version 2>/dev/null; then
      PLATFORM="Windows (WSL) - untested"
    fi ;;
  *) PLATFORM="$OS (unsupported: use macOS, Linux, or WSL on Windows)" ;;
esac
say "Computer: $PLATFORM"

# macOS only (untested on a real Mac): a new Terminal often has no Homebrew and no
# ~/.local/bin on PATH until ~/.zprofile says so. Look there too (appended last, so
# nothing system-wide is shadowed). AIOS_EXTRA_PATH overrides the list (colon
# separated; set but empty = look nowhere extra). Linux: nothing is added.
ADDED=""
if [ -n "${AIOS_EXTRA_PATH+set}" ] || [ "$OS" = Darwin ]; then
  _old_ifs="$IFS"; IFS=:
  # splitting on ':' is the point (globbing is off with set -f)
  set -f
  # shellcheck disable=SC2086
  set -- ${AIOS_EXTRA_PATH-/opt/homebrew/bin:/usr/local/bin:${HOME:-.}/.local/bin}
  set +f
  IFS="$_old_ifs"; [ -n "$_old_ifs" ] || unset IFS
  for _d in "$@"; do
    [ -d "$_d" ] || continue
    case ":$PATH:" in
      *":$_d:"*) ;;
      *) PATH="$PATH:$_d"; ADDED="$ADDED $_d" ;;
    esac
  done
  [ -n "$ADDED" ] && say "Also looking in:$ADDED (not on your PATH yet; see ~/.zprofile notes at the end)"
fi

# Show which GitHub account this is and ask, at the person's own terminal. The account's name AND a code made for this one
# question are a yes. Nothing typed, pasted or piped in before can hold a code that didn't exist yet, so it's just a wrong
# answer; after three, or an odd answer from GitHub, or with no terminal (an agent or a script ran this): stop.
# It stops mistakes: an agent running as the same user could open a terminal of its own, read the code and answer.
# Sets GH_OWNER.
# gh uses a token in the environment before any sign-in, so signing out and in changes nothing. Names only, never a value.
token_note() {
  for _n in GH_TOKEN GITHUB_TOKEN; do
    case "$_n" in GH_TOKEN) _t="${GH_TOKEN:+set}" ;; *) _t="${GITHUB_TOKEN:+set}" ;; esac
    [ -n "$_t" ] && need "$_n is set in this terminal, and GitHub's tool uses it before any sign-in. Run  unset $_n  first, then this script again"
  done
  return 0
}
# No look-alikes: no 0 O, 1 I L. 256 random bytes hold about 31 of these; too few and it's no code, and we stop.
CODE_CHARS=ABCDEFGHJKMNPQRSTUVWXYZ23456789
new_code() { dd if=/dev/urandom bs=256 count=1 2>/dev/null | LC_ALL=C tr -dc "$CODE_CHARS" | cut -c1-4; }
account_now() { gh api user --jq '[.id, .login] | @tsv' 2>/dev/null | head -n 2; }
confirm_account() {
  set +x    # a trace (bash -x) goes to the error output, and would carry the code there
  _acct="$(account_now)"
  _id="${_acct%%	*}"; GH_OWNER="${_acct#*	}"
  case "$_id" in ''|*[!0-9]*) GH_OWNER="" ;; esac
  case "$GH_OWNER" in ''|[-_]*|*[!A-Za-z0-9_-]*)
    if [ "$DRY" = 1 ]; then
      GH_OWNER=""
      if [ "$SIGNED" = 1 ]; then say "   (account unknown: a real run would stop before making anything)"
      else say "   (not signed in: account unknown. A real run asks whose account it is before making anything)"; fi
      return 0
    fi
    say "   GitHub didn't say clearly which account is signed in. Nothing was made."
    need "check it yourself:  gh auth status --hostname github.com   then run this script again"; token_note; return 1 ;;
  esac
  say "   GitHub account signed in on this computer: $GH_OWNER"
  if [ "$DRY" = 1 ]; then
    say "   (dry run: a real run would ask you to type that name and a code before making anything)"; return 0
  fi
  if ! ( : </dev/tty ) 2>/dev/null; then    # in a subshell: in dash a failed redirection on ":" would end this script
    say "   STOPPED. There is no terminal to ask you on, and nobody else can answer this. Nothing was made."
    need "open a terminal yourself and run:  bash install.sh"; return 1
  fi
  unset _code _said _ans    # an exported one would hand the code to every program started below
  for _try in 1 2 3; do
    _code="$(new_code)"
    case "$_code" in
      [$CODE_CHARS][$CODE_CHARS][$CODE_CHARS][$CODE_CHARS]) ;;
      *) _code=""
         say "   STOPPED. I can't make a code for the question on this computer (/dev/urandom, dd, tr or cut isn't working). Nothing was made."
         need "run this in an ordinary terminal window"; return 1 ;;
    esac
    # The code goes to the terminal and nowhere else.
    [ "$_try" = 1 ] || printf '   That was not the name and the code. A new code:\n' >/dev/tty
    printf '   GitHub account signed in here: %s\n' "$GH_OWNER" >/dev/tty
    printf '   Is that YOURS, and where your repo should go? To say yes type that name, a space, and this code: %s\n' "$_code" >/dev/tty
    printf '   Your answer (anything else is a no): ' >/dev/tty
    _ans=""
    IFS= read -r _ans </dev/tty || { _ans=""; _try=end; }
    # the name exactly; the code in any case
    _said="$(printf '%s' "${_ans##* }" | LC_ALL=C tr abcdefghjkmnpqrstuvwxyz ABCDEFGHJKMNPQRSTUVWXYZ)"
    _yes=0
    case "$_ans" in "$GH_OWNER "*) [ "${_ans% *}" = "$GH_OWNER" ] && [ "$_said" = "$_code" ] && _yes=1 ;; esac
    unset _code _said _ans
    [ "$_try" != end ] || break
    [ "$_yes" = 0 ] || break
  done
  if [ "$_yes" = 1 ]; then
    _again="$(account_now)"
    [ "$_again" = "$_acct" ] && return 0
    say
    if [ -z "$_again" ]; then
      say "   STOPPED. You said it's yours, but GitHub didn't answer when I looked again. Nothing was made."
      need "check that this computer is online, then run this script again"; return 1
    fi
    say "   A different account is signed in now than the one you said is yours."
  fi
  say; say "   STOPPED. Nothing was made or changed with that account."
  need "not your account? Sign out:  gh auth logout --hostname github.com   then in:  gh auth login --hostname github.com --web --git-protocol https"
  need "your browser may be signed in to GitHub as someone else: read the name on GitHub's page BEFORE you approve"
  token_note
  return 1
}

# git with no name or address may make one up from the login and the computer's name, and put it in every commit.
# Asked from / and without GIT_DIR: the name of a repo you happen to stand in isn't the new one's.
git_set() { [ -n "$(cd / && unset GIT_DIR GIT_WORK_TREE && git config "$1" 2>/dev/null | tr -d ' \t\r\n')" ]; }
git_name() {
  git_set user.name && git_set user.email && return 0
  say "   git has no name or address for you. It could put this computer's name in every commit."
  if [ -n "$GH_OWNER" ]; then
    need "tell it GitHub's no-reply address for your account (any name will do):"
    say "     git config --global user.name \"$GH_OWNER\""
    say "     git config --global user.email \"$_id+$GH_OWNER@users.noreply.github.com\""
  else
    need "set it with  git config --global user.name  and  user.email ; your no-reply address is on https://github.com/settings/emails"
  fi
  if [ "$DRY" = 1 ]; then say "   (dry run: a real run would stop here until that's set)"; return 0; fi
  say; say "   Nothing was made. Set those, then run this script again."
  return 1
}

STOP=0   # set to 1 when the person must do something before we can go on

# ---- 1. git and gh ---------------------------------------------------------
step "1. Tools: git and the GitHub CLI"
# Run it, do not just look it up: on a Mac without the Command Line Tools, /usr/bin/git
# exists but only opens an install pop-up and fails.
if git --version >/dev/null 2>&1; then
  say "   git: found ($(git --version 2>/dev/null | head -n 1))"
else
  if command -v git >/dev/null 2>&1; then
    say "   git: found but not working (on a Mac this means the Command Line Tools are not installed yet)"
  else
    say "   git: NOT FOUND"
  fi
  need "install git. macOS: run  xcode-select --install   Debian/Ubuntu/WSL: run  sudo apt install git"
  STOP=1
fi
if command -v gh >/dev/null 2>&1; then
  say "   gh:  found ($(gh --version 2>/dev/null | head -n 1))"
else
  say "   gh:  NOT FOUND"
  need "install the GitHub CLI from https://cli.github.com (macOS: brew install gh; Linux: follow the page's steps for your system, not the gh that Debian or Ubuntu packages: GitHub says its 2.45 and 2.46 are broken)"
  [ "$OS" = Darwin ] && need "macOS: no Homebrew yet? See https://brew.sh. It ends by printing two lines for ~/.zprofile; run them, open a new Terminal window, then run this script again"
  STOP=1
fi
[ "$STOP" = 1 ] && { say; say "Install the missing tool(s) above, then run this script again. Nothing else was changed."; exit 1; }

# ---- 2. GitHub sign-in -----------------------------------------------------
step "2. GitHub sign-in"
if gh auth status --hostname github.com >/dev/null 2>&1; then
  SIGNED=1; say "   GitHub: signed in"
else
  say "   GitHub: not signed in"
  need "run this yourself:  gh auth login --hostname github.com --web --git-protocol https   (answer Yes if it asks to authenticate Git; it opens your browser; this script never sees your password or token)"
  token_note
  if [ "$DRY" = 1 ]; then
    say "   (dry run: a real run would stop here until you have signed in)"
  else
    say; say "Sign in, then run this script again."; exit 1
  fi
fi

# ---- 3. your private repo --------------------------------------------------
step "3. Your private repo"
NAME="$(basename "$DIR")"
PARENT="$(dirname "$DIR")"
if [ -d "$DIR/.git" ]; then
  say "   Using the existing repo at $DIR"
elif [ -d "$DIR" ] && [ -n "$(ls -A "$DIR" 2>/dev/null)" ]; then
  say "   $DIR exists, is not empty and is not a git repo. I will not touch it."
  need "pick another folder with --dir, or move that one aside"
  exit 1
else
  confirm_account || exit 1
  git_name || exit 1
  say "   Will create a private repo named '$NAME' from the template $TEMPLATE, in $DIR"
  if [ "$DRY" = 1 ]; then
    say "   would run: (cd $PARENT && gh repo create ${GH_OWNER:+$GH_OWNER/}$NAME --private --template $TEMPLATE --clone)"
  else
    mkdir -p "$PARENT" || { say "   Could not create $PARENT"; exit 1; }
    [ -d "$DIR" ] && rmdir "$DIR" 2>/dev/null   # empty folder: let gh clone into it
    if ! (cd "$PARENT" && gh repo create "$GH_OWNER/$NAME" --private --template "$TEMPLATE" --clone); then
      say "   gh could not create the repo."
      need "if a repo called '$NAME' already exists on your GitHub, run:  GH_HOST=github.com gh repo clone <your-user>/$NAME $DIR   then run this script again"
      exit 1
    fi
  fi
fi

# ---- 4. rules files --------------------------------------------------------
step "4. Rules files"
for f in CLAUDE.md AGENTS.md; do
  if [ -f "$DIR/$f" ]; then
    say "   $f: already there (left alone)"
  elif [ "$DRY" = 1 ]; then
    say "   would copy templates/$f to $f"
  elif [ -f "$DIR/templates/$f" ]; then
    cp "$DIR/templates/$f" "$DIR/$f" && say "   $f: copied from templates/$f (blanks still to fill in)"
  else
    say "   $f: no template found in $DIR/templates (skipped)"
  fi
done

# ---- 5. harness ------------------------------------------------------------
step "5. Your agent program ($HARNESS)"
case "$HARNESS" in
  claude)   CMD=claude;   INSTALL="use the install command on Anthropic's own page, https://code.claude.com/docs/en/setup (guide lesson 1.1), and don't copy it from anywhere else"; SIGNIN="run  claude  and choose your own plan or key when it asks" ;;
  codex)    CMD=codex;    INSTALL="npm install -g @openai/codex   (check https://github.com/openai/codex for the current command)"; SIGNIN="run  codex  and sign in with your own account or key" ;;
  gemini)   CMD=gemini;   INSTALL="npm install -g @google/gemini-cli   (check https://github.com/google-gemini/gemini-cli); preview here, API key only" ; SIGNIN="follow the CLI's own sign-in with your own key" ;;
  opencode) CMD=opencode; INSTALL="see https://opencode.ai for the current official install command"; SIGNIN="connect your own model provider inside opencode" ;;
  goose)    CMD=goose;    INSTALL="see https://block.github.io/goose for the current official install command"; SIGNIN="connect your own model provider inside goose" ;;
  none)     CMD="" ;;
esac
if [ -z "$CMD" ]; then
  say "   Skipped (--harness none)."
elif command -v "$CMD" >/dev/null 2>&1; then
  say "   $CMD: found ($("$CMD" --version 2>/dev/null | head -n 1 | cut -c1-60))"
  need "if you have not signed in yet, $SIGNIN. (This script never does it for you.)"
else
  say "   $CMD: not found. This script does not install it for you."
  need "run the vendor's own installer yourself: $INSTALL"
  need "then $SIGNIN"
fi

# ---- 6. doctor -------------------------------------------------------------
step "6. Health check (aios-doctor)"
DOCTOR=""
# -f, not -x: a ZIP download loses the executable bit. We run it with python3 anyway.
[ -f "$DIR/tools/aios-doctor" ] && DOCTOR="$DIR/tools/aios-doctor"
[ -z "$DOCTOR" ] && [ -f "$SELF_DIR/tools/aios-doctor" ] && DOCTOR="$SELF_DIR/tools/aios-doctor"
if [ ! -d "$DIR/.git" ]; then
  say "   (dry run: the repo does not exist yet, so the doctor has nothing to check)"
elif [ -z "$DOCTOR" ]; then
  say "   aios-doctor not found in $DIR/tools."
elif ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 7) else 1)' >/dev/null 2>&1; then
  need "install python3 3.7 or newer (the doctor needs it; macOS: xcode-select --install or brew install python), then run  python3 $DOCTOR --dir $DIR"
else
  python3 "$DOCTOR" --dir "$DIR"; DOC=$?
  if [ "$DOC" != 0 ]; then
    say; say "A first run normally has a few items to fix (the rules file has blanks, you may not have signed in to your agent program yet). Do them in order and run  python3 $DOCTOR --dir $DIR  again."
  fi
fi

step "Next"
say "   1. cd $DIR"
say "   2. Run your agent program there (for Claude Code:  claude ) and say: continue the guide."
say "      The guide interviews you (lesson 0.3, from setup/intake.md), fills in CLAUDE.md and AGENTS.md, and saves your work as it goes."
if [ -n "$ADDED" ]; then
  say "   macOS PATH (untested on a real Mac): to keep$ADDED on your PATH, add a line like"
  say "     export PATH=\"\$PATH:<folder>\"   (Homebrew: eval \"\$(/opt/homebrew/bin/brew shellenv)\")"
  say "   to ~/.zprofile, then open a new Terminal window."
fi
say "   More: GETTING-STARTED.md"
exit 0
