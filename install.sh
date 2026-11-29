#!/usr/bin/env bash
# AI OS installer. Safe to re-run. Use --dry-run to see what it would do.
#
# What it does: checks git and the GitHub CLI, makes (or reuses) your private
# repo from the template, copies the rules templates into place if they are not
# there yet, prints the official install command for your AI harness, and ends
# by running aios-doctor.
#
# What it never does: ask for or store a password or token, run sudo, or pipe a
# download into a shell. You sign in yourself, when it tells you to.
#
# Usage: bash install.sh [--dry-run] [--dir PATH] [--harness NAME] [--template OWNER/REPO]
#   --dir PATH        where your repo lives (default: $HOME/my-ai-os). An existing
#                     git repo there is reused; an empty or missing folder is created.
#   --harness NAME    claude (default), codex, gemini, opencode, goose or none
#   --template X      the template to copy (default: Built-Simple/ai-os)
#   --dry-run         change nothing; say what would happen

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
    -h|--help) sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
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
  need "install the GitHub CLI from https://cli.github.com (macOS: brew install gh; Linux: follow the page's steps for your system)"
  [ "$OS" = Darwin ] && need "macOS: no Homebrew yet? See https://brew.sh. It ends by printing two lines for ~/.zprofile; run them, open a new Terminal window, then run this script again"
  STOP=1
fi
[ "$STOP" = 1 ] && { say; say "Install the missing tool(s) above, then run this script again. Nothing else was changed."; exit 1; }

# ---- 2. GitHub sign-in -----------------------------------------------------
step "2. GitHub sign-in"
if gh auth status >/dev/null 2>&1; then
  say "   GitHub: signed in"
else
  say "   GitHub: not signed in"
  need "run this yourself:  gh auth login   (it opens your browser; this script never sees your password or token)"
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
  say "   Will create a private repo named '$NAME' from the template $TEMPLATE, in $DIR"
  if [ "$DRY" = 1 ]; then
    say "   would run: (cd $PARENT && gh repo create $NAME --private --template $TEMPLATE --clone)"
  else
    mkdir -p "$PARENT" || { say "   Could not create $PARENT"; exit 1; }
    [ -d "$DIR" ] && rmdir "$DIR" 2>/dev/null   # empty folder: let gh clone into it
    if ! (cd "$PARENT" && gh repo create "$NAME" --private --template "$TEMPLATE" --clone); then
      say "   gh could not create the repo."
      need "if a repo called '$NAME' already exists on your GitHub, run:  gh repo clone <your-user>/$NAME $DIR   then run this script again"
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
step "5. Your AI harness ($HARNESS)"
case "$HARNESS" in
  claude)   CMD=claude;   INSTALL="see https://code.claude.com/docs for the current official install command (for example: npm install -g @anthropic-ai/claude-code)"; SIGNIN="run  claude  and choose your own plan or key when it asks" ;;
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
    say; say "A first run normally has a few items to fix (the rules file has blanks, you may not have signed in to your harness yet). Do them in order and run  python3 $DOCTOR --dir $DIR  again."
  fi
fi

step "Next"
say "   1. cd $DIR"
say "   2. Open your harness there and say: read setup/intake.md, interview me, then fill in CLAUDE.md and AGENTS.md."
say "   3. Save your work:  git add -A && git commit -m \"docs: fill in my rules\" && git push"
if [ -n "$ADDED" ]; then
  say "   macOS PATH (untested on a real Mac): to keep$ADDED on your PATH, add a line like"
  say "     export PATH=\"\$PATH:<folder>\"   (Homebrew: eval \"\$(/opt/homebrew/bin/brew shellenv)\")"
  say "   to ~/.zprofile, then open a new Terminal window."
fi
say "   More: GETTING-STARTED.md"
exit 0
