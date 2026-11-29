#!/usr/bin/env python3
"""Hand-off ledger: one append-only JSONL file that lives in your repo.

  handoff.py open --from S --to S --ask TEXT [--source PATH_OR_URL] [--due MIN_OR_ISO]   -> prints an id
  handoff.py ack ID --by S
  handoff.py block ID --on TEXT
  handoff.py done ID --by S --result TEXT
  handoff.py list [--open] [--to S] [--stale-hours 24]
  handoff.py summary
  handoff.py verify            # exit 1 on duplicate ids or events for unknown ids

State is computed from the events, never edited. Ledger path: $HANDOFF_LEDGER, else
handoffs/ledger.jsonl under the git top-level (or the current directory outside a repo).
Ids look like H-20270301-001-a3f: a per-day counter plus 3 random hex chars, so two
clones that both open "001" on the same day still get different ids after a merge.
Pair the file with `handoffs/ledger.jsonl merge=union` in .gitattributes (see README).
"""
import argparse, fcntl, json, os, secrets, subprocess, sys
from datetime import datetime, timezone, timedelta


def ledger_path():
    p = os.environ.get("HANDOFF_LEDGER")
    if p:
        return p
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        top = os.getcwd()
    return os.path.join(top, "handoffs", "ledger.jsonl")


def now():
    return datetime.now(timezone.utc)


def parse(ts):
    return datetime.fromisoformat(ts)


def read_events():
    p = ledger_path()
    if not os.path.exists(p):
        return []
    out = []
    with open(p) as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                raise SystemExit("%s line %d is not JSON (merge conflict markers?)" % (p, n))
    return out


def append(make_event):
    """Lock, read current events, build the event (may raise), append it as one line."""
    p = ledger_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd = os.open(p, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        ev = make_event(read_events())
        ev["ts"] = now().isoformat(timespec="seconds")
        os.write(fd, (json.dumps(ev, sort_keys=True) + "\n").encode())
        os.fsync(fd)
        return ev
    finally:
        os.close(fd)


def states(events):
    """id -> current state dict."""
    s = {}
    for e in events:
        i = e["id"]
        if e["event"] == "open":
            if i in s:
                continue  # a duplicate open never overwrites the first
            s[i] = dict(id=i, frm=e["from"], to=e["to"], ask=e["ask"], source=e.get("source"),
                        status="open", opened=e["ts"], updated=e["ts"], blocked_on=None,
                        acked_by=None, result=None, due=e.get("due"), done_by=None)
        elif i in s:
            st = s[i]
            st["updated"] = max(st["updated"], e["ts"])
            if e["event"] == "ack":
                st["acked_by"] = e["by"]
                if st["status"] in ("open", "blocked"):
                    st["status"] = "acked"
            elif e["event"] == "block" and st["status"] != "done":
                st["status"] = "blocked"
                st["blocked_on"] = e["on"]
            elif e["event"] == "done":
                st["status"] = "done"
                st["result"] = e["result"]
                st["done_by"] = e["by"]
    return s


def is_stale(st, hours, at=None):
    if st["status"] == "done":
        return False
    return (at or now()) - parse(st["updated"]) > timedelta(hours=hours)


def parse_due(v):
    """--due: minutes from now (a number) or an ISO timestamp (no zone = UTC)."""
    if v is None:
        return None
    try:
        return (now() + timedelta(minutes=float(v))).isoformat(timespec="seconds")
    except ValueError:
        pass
    try:
        t = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        raise SystemExit("--due wants minutes from now or an ISO time, got: %s" % v)
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).isoformat(timespec="seconds")


def is_overdue(st, at=None):
    return bool(st.get("due")) and st["status"] != "done" and (at or now()) > parse(st["due"])


def open_handoff(a):
    def mk(events):
        day = now().strftime("%Y%m%d")
        n = sum(1 for e in events if e["event"] == "open" and e["id"].startswith("H-%s-" % day)) + 1
        ev = {"event": "open", "id": "H-%s-%03d-%s" % (day, n, secrets.token_hex(2)[:3]),
              "from": a.frm, "to": a.to, "ask": a.ask}
        if a.source:
            ev["source"] = a.source
        due = parse_due(getattr(a, "due", None))
        if due:
            ev["due"] = due
        return ev
    return append(mk)["id"]


def _existing(events, i):
    if i not in states(events):
        raise SystemExit("unknown hand-off id: %s" % i)


def _simple(kind, fields):
    def run(a):
        def mk(events):
            _existing(events, a.id)
            ev = {"event": kind, "id": a.id}
            ev.update({k: getattr(a, v) for k, v in fields.items()})
            return ev
        append(mk)
        print({"ack": "acked", "block": "blocked", "done": "done"}[kind], a.id)
    return run


def cmd_open(a):
    print(open_handoff(a))


def cmd_list(a):
    n = now()
    for st in sorted(states(read_events()).values(), key=lambda x: x["id"]):
        if a.open and st["status"] == "done":
            continue
        if a.to and st["to"] != a.to:
            continue
        flag = " STALE" if is_stale(st, a.stale_hours, n) else ""
        extra = " (blocked on: %s)" % st["blocked_on"] if st["status"] == "blocked" else ""
        due = " (due %s%s)" % (st["due"], " OVERDUE" if is_overdue(st, n) else "") if st.get("due") else ""
        print("%s [%s%s] %s -> %s: %s%s%s" % (st["id"], st["status"], flag, st["frm"], st["to"], st["ask"], extra, due))


def summary_counts(stale_hours=24, at=None):
    sts = states(read_events()).values()
    live = [s for s in sts if s["status"] != "done"]
    return {
        "total": len(sts),
        "open": len(live),
        "unacked": sum(1 for s in live if s["status"] == "open"),
        "acked": sum(1 for s in live if s["status"] == "acked"),
        "blocked": sum(1 for s in live if s["status"] == "blocked"),
        "stale": sum(1 for s in live if is_stale(s, stale_hours, at)),
        "done": sum(1 for s in sts if s["status"] == "done"),
    }


def cmd_summary(a):
    print(" ".join("%s=%d" % kv for kv in summary_counts().items()))


def problems(events):
    seen, out = set(), []
    for e in events:
        if e["event"] == "open":
            if e["id"] in seen:
                out.append("duplicate open for %s" % e["id"])
            seen.add(e["id"])
        elif e["id"] not in seen:
            out.append("%s event for unknown id %s" % (e["event"], e["id"]))
    return out


def cmd_verify(a):
    bad = problems(read_events())
    for b in bad:
        print(b)
    if bad:
        sys.exit(1)
    print("ok")


def main(argv=None):
    p = argparse.ArgumentParser(prog="handoff")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("open"); s.add_argument("--from", dest="frm", required=True)
    s.add_argument("--to", required=True); s.add_argument("--ask", required=True); s.add_argument("--source")
    s.add_argument("--due", help="minutes from now, or an ISO time"); s.set_defaults(f=cmd_open)
    s = sub.add_parser("ack"); s.add_argument("id"); s.add_argument("--by", required=True)
    s.set_defaults(f=_simple("ack", {"by": "by"}))
    s = sub.add_parser("block"); s.add_argument("id"); s.add_argument("--on", required=True)
    s.set_defaults(f=_simple("block", {"on": "on"}))
    s = sub.add_parser("done"); s.add_argument("id"); s.add_argument("--by", required=True)
    s.add_argument("--result", required=True); s.set_defaults(f=_simple("done", {"by": "by", "result": "result"}))
    s = sub.add_parser("list"); s.add_argument("--open", action="store_true"); s.add_argument("--to")
    s.add_argument("--stale-hours", type=float, default=24); s.set_defaults(f=cmd_list)
    s = sub.add_parser("summary"); s.set_defaults(f=cmd_summary)
    s = sub.add_parser("verify"); s.set_defaults(f=cmd_verify)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
