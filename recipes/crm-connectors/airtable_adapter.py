"""Airtable as a CRM: a base with tables named like the free CRM's (contacts,
companies, deals, activities) and columns named like the free CRM's columns.
Create it by importing the free CRM's CSV export into Airtable. Token in an env
var (default AIRTABLE_TOKEN); base id in config. Endpoint shapes: to verify."""
import os
import time
from urllib.parse import quote, urlencode

from adapter import CRMAdapter, ConnectorError, CORE_FIELDS, http_json

DEFAULT_TABLES = {"contacts": "contacts", "companies": "companies", "deals": "deals",
                  "activities": "activities"}


def _formula_str(v):
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"


class AirtableAdapter(CRMAdapter):
    name = "airtable"

    def __init__(self, base_id=None, token=None, token_env="AIRTABLE_TOKEN",
                 tables=None, base_url="https://api.airtable.com", extra_fields=None,
                 min_interval=0.21, sleep=time.sleep, **_):
        self._token = token or os.environ.get(token_env)
        if not self._token:
            raise ConnectorError("set %s (an Airtable personal access token)" % token_env)
        if not base_id:
            raise ConnectorError("airtable needs base_id (looks like appXXXXXXXX)")
        self.base_id, self.base = base_id, base_url.rstrip("/")
        self.tables = {**DEFAULT_TABLES, **(tables or {})}
        extra = extra_fields or {}
        self.fields = {e: CORE_FIELDS[e] + list(extra.get(e, [])) for e in CORE_FIELDS}
        self.min_interval, self._sleep, self._last = min_interval, sleep, 0.0

    def _call(self, method, path, body=None):
        gap = self.min_interval - (time.monotonic() - self._last)
        if gap > 0:
            self._sleep(gap)
        self._last = time.monotonic()
        return http_json(method, "%s/v0/%s/%s" % (self.base, self.base_id, path),
                         {"Authorization": "Bearer " + self._token}, body, sleep=self._sleep)

    def _rec(self, entity, obj):
        f = obj.get("fields") or {}
        rec = {k: ("" if f.get(k) is None else f[k]) for k in self.fields[entity]}
        rec["id"] = obj["id"]
        rec["updated_at"] = f.get("updated_at", "")  # written by us on every update
        return rec

    def list(self, entity):
        out, offset = [], None
        while True:
            q = {"pageSize": 100}
            if offset:
                q["offset"] = offset
            res = self._call("GET", "%s?%s" % (quote(self.tables[entity]), urlencode(q)))
            out += [self._rec(entity, o) for o in res.get("records", [])]
            offset = res.get("offset")
            if not offset:
                return out

    def find(self, entity, **query):
        (k, v), = query.items()
        formula = "LOWER({%s})=%s" % (k, _formula_str(str(v).strip().lower()))
        res = self._call("GET", "%s?%s" % (quote(self.tables[entity]),
                                           urlencode({"filterByFormula": formula,
                                                      "maxRecords": 10})))
        return [self._rec(entity, o) for o in res.get("records", [])]

    def _fields(self, entity, record):
        f = {k: record[k] for k in self.fields[entity] if k in record and record[k] is not None}
        f["updated_at"] = record.get("updated_at") or time.strftime(
            "%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
        return f

    def create(self, entity, record):
        res = self._call("POST", quote(self.tables[entity]),
                         {"fields": self._fields(entity, record), "typecast": True})
        return self._rec(entity, res)

    def update(self, entity, rid, record):
        res = self._call("PATCH", "%s/%s" % (quote(self.tables[entity]), quote(str(rid))),
                         {"fields": self._fields(entity, record), "typecast": True})
        return self._rec(entity, res)

    def log_activity(self, activity):
        keys = ("kind", "subject", "body", "outcome", "campaign", "occurred_at")
        f = {k: activity[k] for k in keys if activity.get(k)}
        if activity.get("contact_email"):
            f["contact_email"] = activity["contact_email"]
        res = self._call("POST", quote(self.tables["activities"]),
                         {"fields": f, "typecast": True})
        return {"id": res.get("id", ""), "kind": activity.get("kind", "")}
