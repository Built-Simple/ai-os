"""One adapter interface for every CRM. Records are plain dicts in the free
CRM's schema (see ../crm-free/crm.py), with `id` = the id in THAT system and
`updated_at` as an ISO time. Stdlib only."""
import json
import time
import urllib.error
import urllib.request

ENTITIES = ("companies", "contacts", "deals")  # sync order: parents first
CORE_FIELDS = {
    "contacts": ["name", "email", "phone", "title", "company_id", "status"],
    "companies": ["name", "domain", "industry", "phone", "website"],
    "deals": ["title", "contact_id", "company_id", "stage", "amount", "currency",
              "close_date", "status"],
}
NATURAL_KEY = {"contacts": "email", "companies": "domain", "deals": "title"}
REF_FIELDS = {"contacts": {"company_id": "companies"},
              "deals": {"contact_id": "contacts", "company_id": "companies"}}
ACTIVITY_KINDS = ("call", "email", "meeting", "note")


class ConnectorError(Exception):
    pass


class NotImplementedConnector(ConnectorError):
    pass


def http_json(method, url, headers=None, body=None, retries=3, sleep=time.sleep, timeout=30):
    """JSON over HTTPS. Retries 429/503 honouring Retry-After. Never logs headers."""
    data = json.dumps(body).encode() if body is not None else None
    h = {"Accept": "application/json"}
    if data is not None:
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < retries:
                try:
                    wait = float(e.headers.get("Retry-After", "1"))
                except ValueError:
                    wait = 1.0
                sleep(min(wait, 30))
                continue
            raise ConnectorError("%s %s -> HTTP %s: %s" % (
                method, url.split("?")[0], e.code, e.read()[:200].decode("utf-8", "replace")))
        except urllib.error.URLError as e:
            raise ConnectorError("%s %s failed: %s" % (method, url.split("?")[0], e.reason))


class CRMAdapter:
    """Subclass and implement list/find/create/update/log_activity. Everything
    else (upsert, per-entity helpers) comes free."""
    name = "base"
    fields = CORE_FIELDS            # canonical fields this CRM can carry, per entity

    def list(self, entity):
        raise NotImplementedError

    def find(self, entity, **query):
        """Exact, case-insensitive match on one canonical field, e.g. email=..."""
        raise NotImplementedError

    def create(self, entity, record):
        raise NotImplementedError

    def update(self, entity, rid, record):
        raise NotImplementedError

    def log_activity(self, activity):
        """activity: kind, subject, body, outcome, occurred_at, contact_id/deal_id."""
        raise NotImplementedError

    def upsert(self, entity, record):
        rid = record.get("id")
        if rid:
            return self.update(entity, rid, record)
        key = NATURAL_KEY[entity]
        if record.get(key):
            hits = self.find(entity, **{key: record[key]})
            if hits:
                return self.update(entity, hits[0]["id"], record)
        return self.create(entity, record)

    # thin per-entity wrappers (the shape the task asks for)
    def list_contacts(self): return self.list("contacts")
    def list_companies(self): return self.list("companies")
    def list_deals(self): return self.list("deals")
    def find_contact(self, **q): return self.find("contacts", **q)
    def find_company(self, **q): return self.find("companies", **q)
    def find_deal(self, **q): return self.find("deals", **q)
    def upsert_contact(self, r): return self.upsert("contacts", r)
    def upsert_company(self, r): return self.upsert("companies", r)
    def upsert_deal(self, r): return self.upsert("deals", r)


def pick(record, fields):
    return {k: record[k] for k in fields if k in record and record[k] is not None}


def load_adapter(name, cfg=None, **kw):
    """Build an adapter by name from a config dict (never holds secrets: it names
    the environment variables that do)."""
    cfg = cfg or {}
    if name == "free":
        from free_adapter import FreeAdapter
        return FreeAdapter(**{**cfg, **kw})
    if name == "hubspot":
        from hubspot_adapter import HubSpotAdapter
        return HubSpotAdapter(**{**cfg, **kw})
    if name == "airtable":
        from airtable_adapter import AirtableAdapter
        return AirtableAdapter(**{**cfg, **kw})
    import stub_adapters
    cls = stub_adapters.STUBS.get(name)
    if not cls:
        raise ConnectorError("unknown connector %r (free, hubspot, airtable, %s)"
                             % (name, ", ".join(stub_adapters.STUBS)))
    return cls(**{**cfg, **kw})
