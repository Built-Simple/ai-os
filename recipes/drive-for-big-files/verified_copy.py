#!/usr/bin/env python3
"""Copy files to an rclone remote and prove the copy before anything is deleted.

  verified_copy.py SRC_DIR REMOTE:PATH [--delete-source] [--max-text-mb 5]

1. Refuses a source that holds text files bigger than --max-text-mb (those belong in git history's
   size rules: split or compress them, or pass --allow-big-text).
2. `rclone copy SRC REMOTE` (never `sync`, never deletes on the remote).
3. `rclone check SRC REMOTE --one-way --checksum`: compares hashes (falls back to size on remotes with no
   common hash; add --download for a byte-for-byte read-back, slower).
4. Only if the check passed AND --delete-source was given: removes the local files that were checked.
Exit 0 = copied and verified. Exit 1 = copy or check failed (nothing local is touched). Exit 2 = bad input.
Set $RCLONE to use a different rclone binary.
"""
import argparse, os, subprocess, sys

TEXT_EXT = {".md", ".txt", ".json", ".jsonl", ".csv", ".yaml", ".yml", ".py", ".sh", ".html", ".log"}


def rclone(*args):
    return subprocess.run([os.environ.get("RCLONE", "rclone"), *args, "--log-level", "ERROR"],
                          capture_output=True, text=True)


def big_text(src, max_mb):
    out = []
    for root, _, files in os.walk(src):
        for f in files:
            p = os.path.join(root, f)
            if os.path.splitext(f)[1].lower() in TEXT_EXT and os.path.getsize(p) > max_mb * 1024 * 1024:
                out.append(p)
    return out


def local_files(src):
    return [os.path.join(r, f) for r, _, fs in os.walk(src) for f in fs]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="verified_copy")
    ap.add_argument("src"); ap.add_argument("dest")
    ap.add_argument("--delete-source", action="store_true")
    ap.add_argument("--download", action="store_true", help="read the remote copy back for the check")
    ap.add_argument("--max-text-mb", type=float, default=5)
    ap.add_argument("--allow-big-text", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.src):
        print("source is not a directory: %s" % a.src, file=sys.stderr); return 2
    if ":" not in a.dest.split("/")[0] and not os.path.isdir(a.dest):
        print("dest must be REMOTE:path (or an existing local dir)", file=sys.stderr); return 2
    bt = [] if a.allow_big_text else big_text(a.src, a.max_text_mb)
    if bt:
        print("text files over %g MB (keep text small, or --allow-big-text):" % a.max_text_mb, *bt, sep="\n  ", file=sys.stderr)
        return 2
    files = local_files(a.src)  # the exact set that gets checked, and deleted if asked
    c = rclone("copy", a.src, a.dest)
    if c.returncode:
        print("copy failed: %s" % c.stderr.strip()[-300:], file=sys.stderr); return 1
    chk = ["check", a.src, a.dest, "--one-way", "--checksum"] + (["--download"] if a.download else [])
    v = rclone(*chk)
    if v.returncode:
        print("VERIFY FAILED, source kept: %s" % v.stderr.strip()[-300:], file=sys.stderr); return 1
    print("verified %d file(s) at %s" % (len(files), a.dest))
    if a.delete_source:
        for p in files:
            os.remove(p)
        print("deleted %d local file(s) after a passing check" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
