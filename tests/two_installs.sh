#!/usr/bin/env bash
# Two installs in a row, each in a fresh temporary HOME, with stub gh and claude on PATH.
# Dummy data only. No sign-ins, no network (the doctor's release check is pointed at a local repo).
# Usage: bash tests/two_installs.sh        (prints a transcript; exit 0 if both installs behave)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/aios-two-installs.XXXXXX")"
CORE="$WORK/core"; STUBS="$WORK/stubs"; GITBIN="$WORK/gitbin"
mkdir -p "$CORE" "$STUBS" "$GITBIN"
for t in bash sh env python3 uname dirname basename ls mkdir rmdir cp cat grep sed head cut rm true mv tr dd; do
  p="$(command -v "$t")" && ln -s "$p" "$CORE/$t"
done
ln -s "$(command -v git)" "$GITBIN/git"
cp "$ROOT/tests/stubs/gh" "$STUBS/gh"
printf '#!/usr/bin/env bash\necho "claude 9.9.9 (stub)"\n' > "$STUBS/claude"
chmod +x "$STUBS/gh" "$STUBS/claude"
UP="$WORK/upstream"; git init -q "$UP" && git -C "$UP" symbolic-ref HEAD refs/heads/main
git -C "$UP" -c user.name=t -c user.email=t@example.test commit -q --allow-empty -m r && git -C "$UP" tag v0.1.0
printf '[user]\n\tname = t\n\temail = t@example.test\n' > "$WORK/gitconfig"
FAIL=0; PY="$(command -v python3)"
for N in 1 2; do
  echo; echo "################ INSTALL $N (fresh HOME) ################"
  H="$WORK/home$N"; mkdir -p "$H"
  git init -q --bare "$WORK/remote$N.git" && git -C "$WORK/remote$N.git" symbolic-ref HEAD refs/heads/main
  run() { env -i PATH="$STUBS:$GITBIN:$CORE" HOME="$H" STUB_LOG="$WORK/calls$N.log" STUB_TEMPLATE="$ROOT" \
      STUB_REMOTE="$WORK/remote$N.git" AIOS_UPSTREAM="$UP" AIOS_EXTRA_PATH= GIT_CONFIG_GLOBAL="$WORK/gitconfig" GIT_CONFIG_SYSTEM=/dev/null \
      GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.test GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.test "$@"; }
  # the account question needs a terminal: give it one, and type the stub account's name when it asks
  asked() { run "$PY" - "$@" <<'EOF'
import os, pty, select, sys, time
pid, fd = pty.fork()
if pid == 0:
    os.execvp(sys.argv[1], sys.argv[1:])
buf, done, end = b"", False, time.time() + 90
while time.time() < end:
    if select.select([fd], [], [], 0.5)[0]:
        try:
            c = os.read(fd, 65536)
        except OSError:
            break
        if not c:
            break
        os.write(1, c.replace(b"\r\n", b"\n"))
        buf += c
        if not done and buf.endswith(b"is a no): "):
            done = True
            os.write(fd, b"pat " + buf.rsplit(b"this code: ", 1)[1][:4] + b"\n")
sys.exit(os.WEXITSTATUS(os.waitpid(pid, 0)[1]))
EOF
  }
  : > "$WORK/calls$N.log"
  echo "--- a) install.sh --dry-run"; run bash "$ROOT/install.sh" --dry-run --dir "$H/my-ai-os"; c=$?; echo "[exit $c]"; [ $c = 0 ] || FAIL=1
  [ -e "$H/my-ai-os" ] && { echo "FAIL: dry run created the folder"; FAIL=1; }
  echo "--- b) install.sh (real run, stub gh)"; asked bash "$ROOT/install.sh" --dir "$H/my-ai-os"; c=$?; echo "[exit $c]"; [ $c = 0 ] || FAIL=1
  echo "--- c) install.sh again (must be safe)"; run bash "$ROOT/install.sh" --dir "$H/my-ai-os" | sed -n '/== 3/,/== 5/p'; 
  echo "--- d) fill in the rules (what the person's agent does), push, then aios-doctor"
  ( cd "$H/my-ai-os" && for f in CLAUDE.md AGENTS.md; do printf '# Rules\nFilled in (test data).\n' > "$f"; done \
    && git add -A && git commit -q -m "docs: fill in my rules" \
    && git push -q "$WORK/remote$N.git" main && git update-ref refs/remotes/origin/main main \
    && [ "$(git -C "$WORK/remote$N.git" rev-parse main)" = "$(git rev-parse HEAD)" ] ) || { echo "FAIL: the stand-in remote doesn't hold the work"; FAIL=1; }    # what a push to origin would do; there is no network
  run python3 "$H/my-ai-os/tools/aios-doctor" --dir "$H/my-ai-os"; c=$?; echo "[doctor exit $c]"
  [ $c = 0 ] || { echo "(the stub password manager is absent: a note, not a failure; any other FIX is a failure)"; FAIL=1; }
  echo "--- repo creations by the stub gh: $(grep -c 'repo create' "$WORK/calls$N.log") (expected 1)"
  [ "$(grep -c 'repo create' "$WORK/calls$N.log")" = 1 ] || FAIL=1
done
echo; [ $FAIL = 0 ] && echo "TWO INSTALLS: PASS" || echo "TWO INSTALLS: FAIL"
echo "work folder: $WORK"
exit $FAIL
