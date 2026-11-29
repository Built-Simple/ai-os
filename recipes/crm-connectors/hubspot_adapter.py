"""HubSpot (free CRM tier) as a plain HTTPS client. Private-app token in an env
var (default HUBSPOT_TOKEN). Endpoint shapes are from memory of the v3 CRM API:
every one is marked "to verify" in CONNECTORS.md before first live use."""
import os
import time
from urllib.parse import quote, urlencode

from adapter import (CRMAdapter, ConnectorError, http_json)

PROPS = {
    "contacts": {"email": "email", "phone": "phone", "title": "jobtitle",
                 "company_id": "associatedcompanyid"},
    "companies": {"name": "name", "domain": "domain", "industry": "industry",
                  "phone": "phone", "website": "website"},
    "deals": {"title": "dealname", "stage": "dealstage", "amount": "amount",
              "close_date": "closedate"},
}
FIELDS = {"contacts": ["name", "email", "phone", "title", "company_id"],
          "companies": ["name", "domain", "industry", "phone", "website"],
          "deals": ["title", "stage", "amount", "close_date"]}
# Stock HubSpot sales pipeline ids (to verify); edit to match your account.
DEFAULT_STAGE_MAP = {"lead": "appointmentscheduled", "qualified": "qualifiedtobuy",
                     "proposal": "presentationscheduled", "negotiation": "contractsent",
                     "won": "closedwon", "lost": "closedlost"}
# activity kind -> (object type, body property, title property, association type id)
ACT = {"note": ("notes", "hs_note_body", None, 202),
       "call": ("calls", "hs_call_body", "hs_call_title", 194),
       "email": ("emails", "hs_email_text", "hs_email_subject", 198),
       "meeting": ("meetings", "hs_meeting_body", "hs_meeting_title", 200)}


class HubSpotAdapter(CRMAdapter):
    name = "hubspot"
    fields = FIELDS

    def __init__(self, token=None, token_env="HUBSPOT_TOKEN",
                 base_url="https://api.hubapi.com", stage_map=None,
                 min_interval=0.11, sleep=time.sleep, **_):
        self._token = token or os.environ.get(token_env)
        if not self._token:
            raise ConnectorError("set %s (a HubSpot private-app token)" % token_env)
        self.base = base_url.rstrip("/")
        self.stage_map = dict(DEFAULT_STAGE_MAP if stage_map is None else stage_map)
        self.rev_stage = {v: k for k, v in reversed(list(self.stage_map.items()))}
        self.min_interval, self._sleep, self._last = min_interval, sleep, 0.0

    # -- transport
    def _call(self, method, path, body=None):
        gap = self.min_interval - (time.monotonic() - self._last)
        if gap > 0:
            self._sleep(gap)
        self._last = time.monotonic()
        return http_json(method, self.base + path,
                         {"Authorization": "Bearer " + self._token}, body,
                         sleep=self._sleep)

    # -- mapping
    def _props(self, entity):
        p = list(PROPS[entity].values())
        return p + (["firstname", "lastname"] if entity == "contacts" else [])

    def to_props(self, entity, rec):
        out = {}
        for canon, prop in PROPS[entity].items():
            if canon in rec and rec[canon] is not None:
                v = rec[canon]
                if canon == "stage":
                    v = self.stage_map.get(v, v)
                if canon == "email":
                    v = str(v).strip().lower()
                out[prop] = v
        if entity == "contacts" and "name" in rec:
            first, _, last = str(rec["name"] or "").strip().partition(" ")
            out["firstname"], out["lastname"] = first, last
        return out

    def from_obj(self, entity, obj):
        pr = obj.get("properties") or {}
        rec = {"id": str(obj["id"]), "updated_at": obj.get("updatedAt", "")}
        for canon, prop in PROPS[entity].items():
            v = pr.get(prop)
            rec[canon] = "" if v is None else v
        if entity == "contacts":
            rec["name"] = " ".join(x for x in (pr.get("firstname"), pr.get("lastname")) if x)
        if entity == "deals":
            rec["stage"] = self.rev_stage.get(rec["stage"], rec["stage"])
            rec["status"] = rec["stage"] if rec["stage"] in ("won", "lost") else "open"
            rec["close_date"] = str(rec["close_date"])[:10]
        return rec

    # -- interface
    def list(self, entity):
        after, out = None, []
        while True:
            q = {"limit": 100, "properties": ",".join(self._props(entity))}
            if after:
                q["after"] = after
            res = self._call("GET", "/crm/v3/objects/%s?%s" % (entity, urlencode(q)))
            out += [self.from_obj(entity, o) for o in res.get("results", [])]
            after = ((res.get("paging") or {}).get("next") or {}).get("after")
            if not after:
                return out

    def find(self, entity, **query):
        (k, v), = query.items()
        if k == "name" and entity == "contacts":
            return [r for r in self.list(entity) if r["name"].lower() == str(v).lower()]
        prop = PROPS[entity].get(k)
        if not prop:
            raise ConnectorError("hubspot cannot search %s by %s" % (entity, k))
        v = str(v).strip().lower() if k == "email" else v
        body = {"filterGroups": [{"filters": [{"propertyName": prop, "operator": "EQ",
                                               "value": v}]}],
                "properties": self._props(entity), "limit": 10}
        res = self._call("POST", "/crm/v3/objects/%s/search" % entity, body)
        return [self.from_obj(entity, o) for o in res.get("results", [])]

    def create(self, entity, record):
        res = self._call("POST", "/crm/v3/objects/%s" % entity,
                         {"properties": self.to_props(entity, record)})
        return self.from_obj(entity, res)

    def update(self, entity, rid, record):
        res = self._call("PATCH", "/crm/v3/objects/%s/%s" % (entity, quote(str(rid))),
                         {"properties": self.to_props(entity, record)})
        return self.from_obj(entity, res)

    def log_activity(self, activity):
        kind = activity.get("kind", "note")
        if kind not in ACT:
            raise ConnectorError("unknown activity kind %r" % kind)
        obj, body_p, title_p, assoc = ACT[kind]
        props = {"hs_timestamp": activity.get("occurred_at") or
                 time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 body_p: "%s%s" % (activity.get("body", ""),
                                   ("\n[outcome: %s]" % activity["outcome"])
                                   if activity.get("outcome") else "")}
        if title_p:
            props[title_p] = activity.get("subject", "")
        if kind == "email":
            props["hs_email_direction"] = "EMAIL"
        if kind == "call":
            props["hs_call_status"] = "COMPLETED"
        body = {"properties": props}
        if activity.get("contact_id"):
            body["associations"] = [{"to": {"id": activity["contact_id"]},
                                     "types": [{"associationCategory": "HUBSPOT_DEFINED",
                                                "associationTypeId": assoc}]}]
        res = self._call("POST", "/crm/v3/objects/%s" % obj, body)
        return {"id": str(res.get("id", "")), "kind": kind}
