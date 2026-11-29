#!/usr/bin/env python3
"""crm.py - a tiny, free CRM your agent runs. Python standard library only.

Storage is SQLite (default) or a folder of CSV files (one per table) that
opens in Excel or Google Sheets. Custom fields come from a config file.
Run `python3 crm.py --help`.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import sys
import uuid
from pathlib import Path

TABLES = {
    "contacts": ["id", "name", "email", "phone", "title", "company_id", "source",
                 "owner", "status", "notes", "created_at", "updated_at"],
    "companies": ["id", "name", "domain", "industry", "size", "website", "phone",
                  "notes", "created_at", "updated_at"],
    "deals": ["id", "title", "contact_id", "company_id", "stage", "amount",
              "currency", "close_date", "status", "notes", "created_at", "updated_at"],
    "activities": ["id", "kind", "contact_id", "company_id", "deal_id", "subject",
                   "body", "outcome", "campaign", "occurred_at", "created_at",
                   "updated_at"],
    "tasks": ["id", "title", "contact_id", "deal_id", "due_date", "done", "notes",
              "created_at", "updated_at"],
    "tags": ["id", "tag", "entity", "entity_id", "created_at", "updated_at"],
}
SINGULAR = {"contact": "contacts", "company": "companies", "deal": "deals",
            "activity": "activities", "task": "tasks", "tag": "tags"}
DEFAULTS = {
    "storage": "sqlite",
    "pipeline_stages": ["lead", "contacted", "qualified", "proposal", "negotiation",
                        "won", "lost"],
    "activity_kinds": ["call", "email", "meeting", "note"],
    "outcomes": ["sent", "opened", "replied", "bounced", "spam", "unsubscribed",
                 "won", "lost"],
    "custom_fields": {},
}
STOP_OUTCOMES = {"bounced", "spam", "unsubscribed"}
NATURAL_KEY = {"contacts": "email", "companies": "domain", "deals": "title"}
FIELD_RE = re.compile(r"^[a-z][a-z0-9_]*$")
COL_TYPES = {"text": "TEXT", "integer": "INTEGER", "real": "REAL"}


class CrmError(Exception):
    def __init__(self, msg, code=2):
        super().__init__(msg)
        self.code = code


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def today():
    return dt.datetime.now(dt.timezone.utc).date()


def new_id():
    return uuid.uuid4().hex[:12]


def table_name(t):
    t = (t or "").lower()
    t = SINGULAR.get(t, t)
    if t not in TABLES:
        raise CrmError("unknown table %r (use: %s)" % (t, ", ".join(TABLES)))
    return t


# ---------------------------------------------------------------- config

def home_dir(arg=None):
    return Path(arg or os.environ.get("CRM_HOME")
                or Path.home() / ".local" / "share" / "crm-free")


def load_config(home, path=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    p = Path(path) if path else Path(home) / "crm.config.json"
    if p.exists():
        try:
            user = json.loads(p.read_text())
        except ValueError as e:
            raise CrmError("bad JSON in %s: %s" % (p, e))
        cfg.update(user)
    cfg["custom_fields"] = norm_custom(cfg.get("custom_fields"))
    cfg["_path"] = str(p)
    if cfg["storage"] not in ("sqlite", "csv"):
        raise CrmError("storage must be sqlite or csv")
    return cfg


def norm_custom(cf):
    """Accept {table: [names]} or {table: {name: type}}; return {table: {name: type}}."""
    out = {}
    for t, spec in (cf or {}).items():
        t = table_name(t)
        if isinstance(spec, list):
            spec = {n: "text" for n in spec}
        out[t] = {}
        for name, typ in spec.items():
            if not FIELD_RE.match(name):
                raise CrmError("bad custom field name %r (a-z, 0-9, _)" % name)
            if name in TABLES[t]:
                raise CrmError("custom field %r clashes with a built-in column" % name)
            out[t][name] = typ if typ in COL_TYPES else "text"
    return out


def columns_for(cfg, t):
    return TABLES[t] + list(cfg["custom_fields"].get(t, {}))


# ---------------------------------------------------------------- stores

class SqliteStore:
    def __init__(self, path, cfg):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.cols = {}
        for t in TABLES:
            cols = columns_for(cfg, t)
            types = cfg["custom_fields"].get(t, {})
            defs = ['"id" TEXT PRIMARY KEY'] + [
                '"%s" %s' % (c, COL_TYPES[types.get(c, "text")]) for c in cols[1:]]
            self.db.execute('CREATE TABLE IF NOT EXISTS "%s" (%s)' % (t, ", ".join(defs)))
            have = {r["name"] for r in self.db.execute('PRAGMA table_info("%s")' % t)}
            for c in cols:
                if c not in have:
                    self.db.execute('ALTER TABLE "%s" ADD COLUMN "%s" %s'
                                    % (t, c, COL_TYPES[types.get(c, "text")]))
            self.cols[t] = cols
        self.db.commit()

    def columns(self, t):
        return self.cols[t]

    def all(self, t):
        rows = self.db.execute('SELECT * FROM "%s" ORDER BY created_at, rowid' % t)
        return [{k: ("" if r[k] is None else r[k]) for k in r.keys()} for r in rows]

    def insert(self, t, row):
        ks = list(row)
        self.db.execute('INSERT INTO "%s" (%s) VALUES (%s)' % (
            t, ",".join('"%s"' % k for k in ks), ",".join("?" * len(ks))),
            [row[k] for k in ks])

    def update(self, t, rid, changes):
        ks = list(changes)
        self.db.execute('UPDATE "%s" SET %s WHERE id=?' % (
            t, ",".join('"%s"=?' % k for k in ks)), [changes[k] for k in ks] + [rid])

    def delete(self, t, rid):
        self.db.execute('DELETE FROM "%s" WHERE id=?' % t, (rid,))

    def commit(self):
        self.db.commit()

    def close(self):
        self.db.commit()
        self.db.close()

    def backup_to(self, dest_dir):
        out = Path(dest_dir) / "crm.sqlite"
        self.db.commit()
        b = sqlite3.connect(str(out))
        self.db.backup(b)
        b.close()
        return out


class CsvStore:
    """One CSV per table. Extra columns a person adds in a spreadsheet are kept."""

    def __init__(self, folder, cfg):
        self.dir = Path(folder)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.cols, self.rows, self.dirty = {}, {}, set()
        for t in TABLES:
            cols = columns_for(cfg, t)
            rows = []
            f = self.dir / (t + ".csv")
            if f.exists():
                with open(f, newline="", encoding="utf-8-sig") as fh:
                    rd = csv.DictReader(fh)
                    for extra in (rd.fieldnames or []):
                        if extra and extra not in cols:
                            cols.append(extra)
                    rows = [{c: (r.get(c) or "") for c in cols} for r in rd]
            else:
                self.dirty.add(t)
            self.cols[t], self.rows[t] = cols, rows
        self.flush()

    def columns(self, t):
        return self.cols[t]

    def all(self, t):
        return [dict(r) for r in self.rows[t]]

    def insert(self, t, row):
        self.rows[t].append({c: row.get(c, "") for c in self.cols[t]})
        self.dirty.add(t)

    def update(self, t, rid, changes):
        for r in self.rows[t]:
            if r["id"] == rid:
                r.update(changes)
        self.dirty.add(t)

    def delete(self, t, rid):
        self.rows[t] = [r for r in self.rows[t] if r["id"] != rid]
        self.dirty.add(t)

    def flush(self):
        for t in sorted(self.dirty):
            f = self.dir / (t + ".csv")
            tmp = f.with_suffix(".csv.tmp")
            with open(tmp, "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.DictWriter(fh, fieldnames=self.cols[t], extrasaction="ignore")
                w.writeheader()
                w.writerows(self.rows[t])
            os.replace(tmp, f)
        self.dirty.clear()

    def commit(self):
        self.flush()

    def close(self):
        self.flush()

    def backup_to(self, dest_dir):
        self.flush()
        out = Path(dest_dir) / "sheets"
        shutil.copytree(self.dir, out)
        return out


def open_store(home, cfg):
    home = Path(home)
    if cfg["storage"] == "csv":
        return CsvStore(home / "sheets", cfg)
    return SqliteStore(home / "crm.sqlite", cfg)


# ---------------------------------------------------------------- the CRM

def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


class Crm:
    def __init__(self, home, cfg):
        self.home, self.cfg = Path(home), cfg
        self.store = open_store(home, cfg)

    def close(self):
        self.store.close()

    # -- helpers
    def cols(self, t):
        return self.store.columns(t)

    def get(self, t, rid):
        for r in self.store.all(t):
            if r["id"] == rid:
                return r
        return None

    def _clean(self, t, fields):
        ok = set(self.cols(t))
        bad = [k for k in fields if k not in ok]
        if bad:
            raise CrmError("unknown field(s) %s on %s. Built-in: %s. Add a custom field "
                           "with `field-add %s <name>`." % (
                               ", ".join(bad), t, ", ".join(TABLES[t]), t))
        return {k: ("" if v is None else v) for k, v in fields.items()}

    def _check_values(self, t, f):
        if t == "deals" and f.get("stage") and f["stage"] not in self.cfg["pipeline_stages"]:
            raise CrmError("stage %r not in pipeline_stages %s"
                           % (f["stage"], self.cfg["pipeline_stages"]))
        if t == "activities":
            if f.get("kind") and f["kind"] not in self.cfg["activity_kinds"]:
                raise CrmError("kind %r not in %s" % (f["kind"], self.cfg["activity_kinds"]))
            if f.get("outcome") and f["outcome"] not in self.cfg["outcomes"]:
                raise CrmError("outcome %r not in %s" % (f["outcome"], self.cfg["outcomes"]))

    def resolve(self, t, ref):
        """Find one record by id, then by natural key (email / domain / name / title)."""
        if not ref:
            return None
        rows = self.store.all(t)
        for r in rows:
            if r["id"] == ref:
                return r
        keys = {"contacts": ["email", "name"], "companies": ["domain", "name"],
                "deals": ["title"], "tasks": ["title"]}.get(t, [])
        for k in keys:
            hits = [r for r in rows if str(r.get(k, "")).lower() == str(ref).lower()]
            if len(hits) == 1:
                return hits[0]
            if len(hits) > 1:
                raise CrmError("%r matches %d %s by %s; use the id" % (ref, len(hits), t, k))
        return None

    def need(self, t, ref):
        r = self.resolve(t, ref)
        if not r:
            raise CrmError("no %s matches %r" % (t[:-1] if t != "companies" else "company", ref))
        return r

    def _dup(self, t, f):
        k = NATURAL_KEY.get(t)
        if not k or not f.get(k):
            return None
        for r in self.store.all(t):
            if str(r.get(k, "")).strip().lower() == str(f[k]).strip().lower():
                return r
        return None

    # -- commands
    def add(self, t, fields, upsert=False):
        t = table_name(t)
        f = self._clean(t, fields)
        self._check_values(t, f)
        dup = self._dup(t, f)
        if dup:
            if upsert:
                return self.update(t, dup["id"], {k: v for k, v in f.items() if k != "id"})
            raise CrmError("duplicate: %s %s already has %s=%s"
                           % (t[:-1], dup["id"], NATURAL_KEY[t], f[NATURAL_KEY[t]]), code=3)
        ts = now()
        row = {c: "" for c in self.cols(t)}
        row.update(f)
        row["id"] = f.get("id") or new_id()
        row.setdefault("created_at", ts)
        row["created_at"] = f.get("created_at") or ts
        row["updated_at"] = f.get("updated_at") or ts
        if t == "contacts" and not row["status"]:
            row["status"] = "new"
        if t == "deals":
            row["stage"] = row["stage"] or self.cfg["pipeline_stages"][0]
            row["status"] = row["status"] or "open"
        if t == "tasks" and row["done"] == "":
            row["done"] = "0"
        if t == "activities":
            row["occurred_at"] = row["occurred_at"] or ts
        self.store.insert(t, row)
        if t == "activities":
            self._outcome_effects(row)
        return row

    def update(self, t, rid, fields):
        t = table_name(t)
        rec = self.need(t, rid)
        f = self._clean(t, fields)
        f.pop("id", None)
        self._check_values(t, f)
        if t == "deals" and "stage" in f and "status" not in f:
            if f["stage"] in ("won", "lost"):
                f["status"] = f["stage"]
            elif rec.get("status") in ("won", "lost"):
                f["status"] = "open"
        f.setdefault("updated_at", now())
        self.store.update(t, rec["id"], f)
        rec = dict(rec, **f)
        if t == "activities" and "outcome" in f:
            self._outcome_effects(rec)
        return rec

    def _outcome_effects(self, act):
        """Real-world feedback: hard stops protect the sender, won/lost close the deal."""
        out = act.get("outcome", "")
        if out in STOP_OUTCOMES and act.get("contact_id"):
            c = self.get("contacts", act["contact_id"])
            if c and c.get("status") != "do_not_contact":
                self.store.update("contacts", c["id"],
                                  {"status": "do_not_contact", "updated_at": now()})
        if out in ("won", "lost") and act.get("deal_id"):
            d = self.get("deals", act["deal_id"])
            if d and d.get("status") != out:
                self.store.update("deals", d["id"], {"stage": out, "status": out,
                                                     "updated_at": now()})

    def find(self, t, query=None, where=None, tag=None, limit=50):
        t = table_name(t)
        rows = self.store.all(t)
        if tag:
            ids = {x["entity_id"] for x in self.store.all("tags")
                   if x["entity"] == t and x["tag"].lower() == tag.lower()}
            rows = [r for r in rows if r["id"] in ids]
        for k, v in (where or {}).items():
            if k not in self.cols(t):
                raise CrmError("unknown field %r on %s" % (k, t))
            rows = [r for r in rows if str(r.get(k, "")).lower() == str(v).lower()]
        if query:
            q = query.lower()
            rows = [r for r in rows if any(q in str(v).lower() for v in r.values())]
        return rows[:limit] if limit else rows

    def log_activity(self, kind, contact=None, deal=None, company=None, subject="",
                     body="", outcome="", campaign="", occurred_at="", **extra):
        c = self.need("contacts", contact) if contact else None
        d = self.need("deals", deal) if deal else None
        co = self.need("companies", company) if company else None
        f = {"kind": kind, "subject": subject, "body": body, "outcome": outcome,
             "campaign": campaign, "occurred_at": occurred_at}
        f.update(extra)
        if c:
            f["contact_id"] = c["id"]
        if d:
            f["deal_id"] = d["id"]
            f["contact_id"] = f.get("contact_id") or d.get("contact_id", "")
        f["company_id"] = (co["id"] if co else (c or {}).get("company_id", "")
                           or (d or {}).get("company_id", ""))
        return self.add("activities", f)

    def list_due(self, days=0):
        cutoff = (today() + dt.timedelta(days=days)).isoformat()
        tasks = [r for r in self.store.all("tasks")
                 if r["done"] not in ("1", 1, "true", "yes") and r["due_date"]
                 and r["due_date"][:10] <= cutoff]
        deals = [r for r in self.store.all("deals")
                 if r["status"] == "open" and r["close_date"] and r["close_date"][:10] <= cutoff]
        key = lambda r: r.get("due_date") or r.get("close_date")
        return {"cutoff": cutoff, "tasks": sorted(tasks, key=key),
                "deals_closing": sorted(deals, key=key)}

    def pipeline(self):
        stages = list(self.cfg["pipeline_stages"])
        deals = self.store.all("deals")
        for d in deals:
            if d["stage"] not in stages:
                stages.append(d["stage"])
        out = []
        for s in stages:
            ds = [d for d in deals if d["stage"] == s]
            total = 0.0
            for d in ds:
                try:
                    total += float(d["amount"] or 0)
                except ValueError:
                    pass
            out.append({"stage": s, "count": len(ds), "amount": round(total, 2)})
        return out

    def outcomes(self, campaign=None, kind=None):
        def summarize(acts):
            recorded = [a for a in acts if a["outcome"]]
            by = {}
            for a in recorded:
                by[a["outcome"]] = by.get(a["outcome"], 0) + 1
            n = len(recorded)
            rates = {k: round(v / n, 4) for k, v in by.items()} if n else {}
            return {"activities": len(acts), "with_outcome": n,
                    "pending_outcome": len(acts) - n, "by_outcome": by, "rates": rates}
        acts = self.store.all("activities")
        if campaign:
            acts = [a for a in acts if a["campaign"] == campaign]
        if kind:
            acts = [a for a in acts if a["kind"] == kind]
        res = summarize(acts)
        if not campaign:
            names = sorted({a["campaign"] for a in acts if a["campaign"]})
            res["campaigns"] = {n: summarize([a for a in acts if a["campaign"] == n])
                                for n in names}
        return res

    def tag(self, t, ref, tag, remove=False):
        t = table_name(t)
        rec = self.need(t, ref)
        have = [x for x in self.store.all("tags")
                if x["entity"] == t and x["entity_id"] == rec["id"]
                and x["tag"].lower() == tag.lower()]
        if remove:
            for x in have:
                self.store.delete("tags", x["id"])
            return {"removed": len(have)}
        if have:
            return have[0]
        return self.add("tags", {"tag": tag, "entity": t, "entity_id": rec["id"]})

    def dedupe(self, t, merge=False):
        t = table_name(t)
        if t not in ("contacts", "companies", "deals"):
            raise CrmError("dedupe works on contacts, companies or deals")

        def key(r):
            if t == "contacts":
                return (r["email"] or "").strip().lower()
            if t == "companies":
                return (r["domain"] or r["name"] or "").strip().lower()
            return ((r["title"] or "").strip().lower(), r["company_id"])
        groups = {}
        for r in self.store.all(t):
            k = key(r)
            if k and k != ("", ""):
                groups.setdefault(k, []).append(r)
        dups = [g for g in groups.values() if len(g) > 1]
        report = {"groups": [[r["id"] for r in g] for g in dups], "merged": 0}
        if not merge:
            return report
        refs = {"contacts": [("activities", "contact_id"), ("tasks", "contact_id"),
                             ("deals", "contact_id")],
                "companies": [("contacts", "company_id"), ("deals", "company_id"),
                              ("activities", "company_id")],
                "deals": [("activities", "deal_id"), ("tasks", "deal_id")]}[t]
        for g in dups:
            keep, rest = g[0], g[1:]
            for d in rest:
                fill = {k: v for k, v in d.items()
                        if k not in ("id", "created_at", "updated_at") and v != ""
                        and keep.get(k, "") == ""}
                if fill:
                    fill["updated_at"] = now()
                    self.store.update(t, keep["id"], fill)
                    keep.update(fill)
                for tbl, col in refs:
                    for r in self.store.all(tbl):
                        if r[col] == d["id"]:
                            self.store.update(tbl, r["id"], {col: keep["id"]})
                for x in self.store.all("tags"):
                    if x["entity"] == t and x["entity_id"] == d["id"]:
                        self.store.update("tags", x["id"], {"entity_id": keep["id"]})
                self.store.delete(t, d["id"])
                report["merged"] += 1
        return report

    def add_field(self, t, name, typ="text"):
        t = table_name(t)
        cf = norm_custom({t: {name: typ}})
        p = Path(self.cfg["_path"])
        user = json.loads(p.read_text()) if p.exists() else {}
        user.setdefault("custom_fields", {})
        user["custom_fields"].setdefault(t, {})
        if isinstance(user["custom_fields"][t], list):
            user["custom_fields"][t] = {n: "text" for n in user["custom_fields"][t]}
        user["custom_fields"][t][name] = cf[t][name]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(user, indent=2) + "\n")
        return {"table": t, "field": name, "type": cf[t][name],
                "note": "takes effect on the next command"}

    def import_csv(self, t, path, mapping=None, key=None, add_unknown=False):
        t = table_name(t)
        mapping = mapping or {}
        key = key or NATURAL_KEY.get(t)
        with open(path, newline="", encoding="utf-8-sig") as fh:
            rd = csv.DictReader(fh)
            headers = rd.fieldnames or []
            rows = list(rd)
        colmap, unknown = {}, []
        known = set(self.cols(t))
        for h in headers:
            tgt = mapping.get(h) or mapping.get(norm_header(h)) or norm_header(h)
            if tgt in known:
                colmap[h] = tgt
            elif add_unknown and FIELD_RE.match(tgt):
                self.add_field(t, tgt)
                self.cfg["custom_fields"].setdefault(t, {})[tgt] = "text"
                self.reopen()
                known = set(self.cols(t))
                colmap[h] = tgt
            else:
                unknown.append(h)
        created = updated = skipped = 0
        for r in rows:
            f = {colmap[h]: (v or "").strip() for h, v in r.items() if h in colmap}
            f = {k: v for k, v in f.items() if v != "" or k == "id"}
            if not f:
                skipped += 1
                continue
            existing = None
            if key and f.get(key):
                existing = self._dup_on(t, key, f[key])
            if existing:
                f.pop("id", None)
                f.pop("created_at", None)
                if f:
                    self.update(t, existing["id"], f)
                updated += 1
            else:
                f.pop("id", None) if self.get(t, f.get("id", "")) else None
                self.add(t, f)
                created += 1
        return {"created": created, "updated": updated, "skipped": skipped,
                "ignored_columns": unknown}

    def _dup_on(self, t, key, value):
        for r in self.store.all(t):
            if str(r.get(key, "")).strip().lower() == str(value).strip().lower():
                return r
        return None

    def reopen(self):
        self.store.close()
        self.store = open_store(self.home, self.cfg)

    def export_csv(self, t, path):
        t = table_name(t)
        path = Path(path)
        if path.is_dir():
            path = path / (t + ".csv")
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = self.store.all(t)
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=self.cols(t), extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        return {"table": t, "rows": len(rows), "path": str(path)}

    def backup(self, dest):
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        d = Path(dest) / ("crm-backup-" + stamp)
        d.mkdir(parents=True)
        out = self.store.backup_to(d)
        if Path(self.cfg["_path"]).exists():
            shutil.copy(self.cfg["_path"], d / "crm.config.json")
        return {"backup": str(d), "data": str(out)}


# ---------------------------------------------------------------- CLI

def parse_sets(sets, data=None):
    out = json.loads(data) if data else {}
    if not isinstance(out, dict):
        raise CrmError("--data must be a JSON object")
    for s in sets or []:
        if "=" not in s:
            raise CrmError("--set needs key=value, got %r" % s)
        k, v = s.split("=", 1)
        out[k.strip()] = v
    return out


def render(obj):
    def line(r):
        return "  ".join("%s=%s" % (k, v) for k, v in r.items() if v not in ("", None))
    if isinstance(obj, list):
        return "\n".join(line(r) if isinstance(r, dict) else str(r) for r in obj) or "(none)"
    if isinstance(obj, dict):
        flat = {k: v for k, v in obj.items() if not isinstance(v, (list, dict))}
        parts = [line(flat)]
        for k, v in obj.items():
            if isinstance(v, list):
                parts.append("%s:\n%s" % (k, "\n".join(
                    "  " + (line(x) if isinstance(x, dict) else str(x)) for x in v) or "  (none)"))
            elif isinstance(v, dict):
                parts.append("%s: %s" % (k, json.dumps(v)))
        return "\n".join(p for p in parts if p)
    return str(obj)


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="JSON output")
    common.add_argument("--home", default=argparse.SUPPRESS, help="data folder")
    common.add_argument("--config", default=argparse.SUPPRESS, help="config file")
    p = argparse.ArgumentParser(prog="crm.py", description=__doc__.splitlines()[0],
                                parents=[common])
    sub = p.add_subparsers(dest="cmd", required=True)

    def cmd(name, help_):
        return sub.add_parser(name, parents=[common], help=help_)
    cmd("init", "create the data folder and a starter config")
    s = cmd("add", "add a record")
    s.add_argument("table"); s.add_argument("--set", action="append")
    s.add_argument("--data"); s.add_argument("--upsert", action="store_true")
    s = cmd("find", "search a table")
    s.add_argument("table"); s.add_argument("query", nargs="?")
    s.add_argument("--where", action="append", help="field=value")
    s.add_argument("--tag"); s.add_argument("--limit", type=int, default=50)
    s = cmd("update", "change a record (id, email, domain or title)")
    s.add_argument("table"); s.add_argument("ref")
    s.add_argument("--set", action="append"); s.add_argument("--data")
    s = cmd("log-activity", "log a call/email/meeting/note and its outcome")
    s.add_argument("--kind", required=True); s.add_argument("--contact")
    s.add_argument("--deal"); s.add_argument("--company")
    s.add_argument("--subject", default=""); s.add_argument("--body", default="")
    s.add_argument("--outcome", default=""); s.add_argument("--campaign", default="")
    s.add_argument("--at", default="")
    s = cmd("outcome", "record or change the outcome of an activity")
    s.add_argument("activity_id"); s.add_argument("outcome")
    s = cmd("outcomes", "report outcome counts and rates (the feedback loop)")
    s.add_argument("--campaign"); s.add_argument("--kind")
    s = cmd("list-due", "tasks due and deals closing")
    s.add_argument("--days", type=int, default=0)
    cmd("pipeline", "deals per stage")
    s = cmd("import-csv", "import a CSV into a table")
    s.add_argument("table"); s.add_argument("file")
    s.add_argument("--map", action="append", help='"Their Header=our_field"')
    s.add_argument("--key", help="match existing rows on this field")
    s.add_argument("--add-unknown", action="store_true",
                   help="create custom fields for unknown columns")
    s = cmd("export-csv", "export a table (or all, with --all) to CSV")
    s.add_argument("table", nargs="?"); s.add_argument("path")
    s.add_argument("--all", action="store_true")
    s = cmd("dedupe", "find (or --merge) duplicates")
    s.add_argument("table"); s.add_argument("--merge", action="store_true")
    s = cmd("tag", "tag a record")
    s.add_argument("table"); s.add_argument("ref"); s.add_argument("tag")
    s.add_argument("--remove", action="store_true")
    s = cmd("field-add", "add a custom field (no code change)")
    s.add_argument("table"); s.add_argument("name")
    s.add_argument("--type", default="text", choices=list(COL_TYPES))
    s = cmd("backup", "copy the data to a dated folder")
    s.add_argument("dest")
    return p


def run(args):
    home = home_dir(args.home)
    if args.cmd == "init":
        home.mkdir(parents=True, exist_ok=True)
        cp = Path(args.config) if args.config else home / "crm.config.json"
        if not cp.exists():
            cp.write_text(json.dumps({k: DEFAULTS[k] for k in
                                      ("storage", "pipeline_stages", "outcomes")}
                                     | {"custom_fields": {}}, indent=2) + "\n")
        crm = Crm(home, load_config(home, args.config))
        crm.close()
        return {"home": str(home), "config": str(cp), "storage": crm.cfg["storage"]}
    crm = Crm(home, load_config(home, args.config))
    try:
        c = args.cmd
        if c == "add":
            return crm.add(args.table, parse_sets(args.set, args.data), args.upsert)
        if c == "find":
            return crm.find(args.table, args.query, parse_sets(args.where),
                            args.tag, args.limit)
        if c == "update":
            return crm.update(args.table, args.ref, parse_sets(args.set, args.data))
        if c == "log-activity":
            return crm.log_activity(args.kind, args.contact, args.deal, args.company,
                                    args.subject, args.body, args.outcome,
                                    args.campaign, args.at)
        if c == "outcome":
            return crm.update("activities", args.activity_id, {"outcome": args.outcome})
        if c == "outcomes":
            return crm.outcomes(args.campaign, args.kind)
        if c == "list-due":
            return crm.list_due(args.days)
        if c == "pipeline":
            return crm.pipeline()
        if c == "import-csv":
            return crm.import_csv(args.table, args.file, parse_sets(args.map),
                                  args.key, args.add_unknown)
        if c == "export-csv":
            if args.all:
                return [crm.export_csv(t, args.path) for t in TABLES]
            if not args.table:
                raise CrmError("give a table, or --all with a folder path")
            return crm.export_csv(args.table, args.path)
        if c == "dedupe":
            return crm.dedupe(args.table, args.merge)
        if c == "tag":
            return crm.tag(args.table, args.ref, args.tag, args.remove)
        if c == "field-add":
            return crm.add_field(args.table, args.name, args.type)
        if c == "backup":
            return crm.backup(args.dest)
        raise CrmError("unknown command")
    finally:
        crm.close()


def main(argv=None, out=None, err=None):
    out, err = out or sys.stdout, err or sys.stderr
    args = build_parser().parse_args(argv)
    for k, v in ("json", False), ("home", None), ("config", None):
        if not hasattr(args, k):
            setattr(args, k, v)
    try:
        res = run(args)
    except CrmError as e:
        err.write(json.dumps({"error": str(e)}) + "\n" if args.json else "error: %s\n" % e)
        return e.code
    out.write((json.dumps(res, indent=2, ensure_ascii=False) if args.json else render(res)) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
