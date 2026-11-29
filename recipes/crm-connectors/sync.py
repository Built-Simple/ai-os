#!/usr/bin/env python3
"""Two-way sync between two CRMs behind the adapter interface (default: the free
CRM <-> another). DRY-RUN unless --apply. Last-write-wins on conflicts.

  python3 sync.py --b hubspot                 # show what would change
  python3 sync.py --b hubspot --apply         # do it

Rules (also in README.md):
  * Records pair up by a remembered id map, else by natural key (email, domain, title).
  * Only fields BOTH sides can carry are synced.
  * If only one side changed since the last sync, that side wins. If both changed
    (a conflict), the newer updated_at wins; a tie goes to side A.
  * Deletions are NOT synced: a record deleted on one side is re-created from the other.
  * Activities are not synced; push them with adapter.log_activity().
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adapter import ENTITIES, NATURAL_KEY, REF_FIELDS, ConnectorError, load_adapter  # noqa: E402


def norm(field, v):
    if v is None:
        return ""
    s = " ".join(str(v).split())
    if field == "email":
        s = s.lower()
    if field == "amount" and re.fullmatch(r"-?\d+(\.\d+)?", s):
        s = "%.10g" % float(s)
    if field in ("close_date",):
        s = s[:10]
    return s


def ts(v):
    try:
        d = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.timestamp()
    except ValueError:
        return 0.0


def digest(canon):
    return hashlib.sha256(json.dumps(canon, sort_keys=True).encode()).hexdigest()[:16]


def load_state(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {"map": {}, "hash": {}}


def save_state(path, state):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    os.replace(tmp, p)


def sync(a, b, entities=ENTITIES, state_path=None, apply=False):
    state = load_state(state_path) if state_path else {"map": {}, "hash": {}}
    actions, errors = [], []
    for e in [x for x in ENTITIES if x in entities]:
        fields = [f for f in a.fields[e] if f in b.fields[e]]
        recs_a = {r["id"]: r for r in a.list(e)}
        recs_b = {r["id"]: r for r in b.list(e)}
        emap = state["map"].setdefault(e, {})
        ehash = state["hash"].setdefault(e, {})
        for aid in [k for k, v in emap.items() if k not in recs_a or v not in recs_b]:
            emap.pop(aid), ehash.pop(aid, None)      # deleted somewhere: re-create, do not delete
        key = NATURAL_KEY[e]
        if key in fields:
            used_b = set(emap.values())
            by_key = {}
            for r in recs_b.values():
                k = norm(key, r.get(key))
                if k and r["id"] not in used_b:
                    by_key.setdefault(k, r["id"])
            for r in recs_a.values():
                k = norm(key, r.get(key))
                if r["id"] not in emap and k in by_key:
                    emap[r["id"]] = by_key.pop(k)

        refs = REF_FIELDS.get(e, {})
        ab = {x: dict(state["map"].get(x, {})) for x in set(refs.values())}
        ba = {x: {v: k for k, v in m.items()} for x, m in ab.items()}

        def canon_a(r):
            return {f: norm(f, r.get(f)) for f in fields}

        def canon_b(r):                              # refs translated into A's id space
            c = {f: norm(f, r.get(f)) for f in fields}
            for f, ent in refs.items():
                if f in c:
                    c[f] = ba[ent].get(c[f], "")
            return c

        def to_b(c):                                 # A-space canon -> payload for B
            p = dict(c)
            for f, ent in refs.items():
                if f in p:
                    p[f] = ab[ent].get(p[f], "")
            return p

        todo = [(aid, emap[aid]) for aid in recs_a if aid in emap]
        def stash(aid, ca, cb):                      # what each side looked like after the sync
            ehash[aid] = {"a": digest(ca), "b": digest(cb)}

        for aid, bid in todo:
            ca, cb = canon_a(recs_a[aid]), canon_b(recs_b[bid])
            last = ehash.get(aid)
            label = ca.get(key) or ca.get("name") or aid
            if ca == cb:
                stash(aid, ca, cb)
                continue
            last = last if isinstance(last, dict) else {}
            changed_a = digest(ca) != last.get("a")
            changed_b = digest(cb) != last.get("b")
            if not (changed_a or changed_b):         # differ only by how each side stores it
                continue
            conflict = changed_a and changed_b
            if conflict:
                a_wins = ts(recs_a[aid].get("updated_at")) >= ts(recs_b[bid].get("updated_at"))
            else:
                a_wins = changed_a
            diff = [f for f in fields if ca[f] != cb[f]]
            act = {"entity": e, "action": "update_b" if a_wins else "update_a", "a_id": aid,
                   "b_id": bid, "key": label, "conflict": conflict, "fields": diff,
                   "winner": "a" if a_wins else "b"}
            actions.append(act)
            if apply:
                try:
                    if a_wins:
                        stash(aid, ca, canon_b(b.update(e, bid, to_b(ca))))
                    else:
                        stash(aid, canon_a(a.update(e, aid, dict(cb))), cb)
                except Exception as ex:
                    act["error"] = str(ex)
                    errors.append("%s %s: %s" % (e, label, ex))
        # unpaired records are created on the other side
        for aid, r in recs_a.items():
            if aid in emap:
                continue
            c = canon_a(r)
            act = {"entity": e, "action": "create_b", "a_id": aid, "b_id": None,
                   "key": c.get(key) or c.get("name") or aid, "conflict": False,
                   "fields": [f for f in fields if c[f]]}
            actions.append(act)
            if apply:
                try:
                    new = b.create(e, to_b(c))
                    emap[aid] = new["id"]
                    stash(aid, c, canon_b(new))
                except Exception as ex:
                    act["error"] = str(ex)
                    errors.append("%s %s: %s" % (e, act["key"], ex))
        inv = {v: k for k, v in emap.items()}
        for bid, r in recs_b.items():
            if bid in inv:
                continue
            c = canon_b(r)
            act = {"entity": e, "action": "create_a", "a_id": None, "b_id": bid,
                   "key": c.get(key) or c.get("name") or bid, "conflict": False,
                   "fields": [f for f in fields if c[f]]}
            actions.append(act)
            if apply:
                try:
                    new = a.create(e, dict(c))
                    emap[new["id"]] = bid
                    stash(new["id"], canon_a(new), c)
                except Exception as ex:
                    act["error"] = str(ex)
                    errors.append("%s %s: %s" % (e, act["key"], ex))
    if apply and state_path:
        save_state(state_path, state)
    summary = {}
    for x in actions:
        summary[x["action"]] = summary.get(x["action"], 0) + 1
    summary["conflicts"] = sum(1 for x in actions if x["conflict"])
    return {"dry_run": not apply, "summary": summary, "actions": actions, "errors": errors}


def main(argv=None, out=None):
    out = out or sys.stdout
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--a", default="free")
    ap.add_argument("--b", required=True)
    ap.add_argument("--home", help="free CRM data folder (default $CRM_HOME)")
    ap.add_argument("--connectors", help="connectors.json (default <home>/connectors.json)")
    ap.add_argument("--entities", default=",".join(ENTITIES))
    ap.add_argument("--state")
    ap.add_argument("--apply", action="store_true", help="write changes (default is dry-run)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    home = Path(args.home or os.environ.get("CRM_HOME")
                or Path.home() / ".local" / "share" / "crm-free")
    cfgp = Path(args.connectors) if args.connectors else home / "connectors.json"
    cfg = json.loads(cfgp.read_text()) if cfgp.exists() else {}
    cfg.setdefault("free", {})["home"] = str(home)
    try:
        a, b = load_adapter(args.a, cfg.get(args.a)), load_adapter(args.b, cfg.get(args.b))
        state = args.state or str(home / ("sync-state-%s-%s.json" % (args.a, args.b)))
        res = sync(a, b, args.entities.split(","), state, args.apply)
    except ConnectorError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    finally:
        for x in ("a", "b"):
            c = locals().get(x)
            if c is not None and hasattr(c, "close"):
                c.close()
    if args.json:
        out.write(json.dumps(res, indent=2) + "\n")
    else:
        out.write("%s: %s\n" % ("DRY RUN (nothing written; add --apply)" if res["dry_run"]
                                else "APPLIED", json.dumps(res["summary"])))
        for x in res["actions"]:
            out.write("  %-10s %-9s %s%s%s\n" % (x["action"], x["entity"], x["key"],
                      "  [conflict, winner=%s]" % x["winner"] if x["conflict"] else "",
                      "  ERROR " + x["error"] if x.get("error") else ""))
        for e in res["errors"]:
            out.write("error: %s\n" % e)
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
