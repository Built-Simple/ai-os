"""Adapter over the free CRM (../crm-free/crm.py), so it is swappable with any
paid CRM. Find crm.py next to this recipe, or set CRM_FREE_DIR."""
import os
import sys
from pathlib import Path

from adapter import CRMAdapter, CORE_FIELDS, ConnectorError


def _import_crm():
    d = os.environ.get("CRM_FREE_DIR") or str(Path(__file__).resolve().parent.parent / "crm-free")
    if not (Path(d) / "crm.py").exists():
        raise ConnectorError("crm.py not found in %s (set CRM_FREE_DIR)" % d)
    if d not in sys.path:
        sys.path.insert(0, d)
    import crm
    return crm


class FreeAdapter(CRMAdapter):
    name = "free"

    def __init__(self, home=None, config=None, crm_obj=None, **_):
        self.crmmod = _import_crm()
        h = self.crmmod.home_dir(home)
        self.crm = crm_obj or self.crmmod.Crm(h, self.crmmod.load_config(h, config))
        self.home = h
        # carry custom fields too, so a sync between two free CRMs loses nothing
        self.fields = {e: CORE_FIELDS[e] + list(self.crm.cfg["custom_fields"].get(e, {}))
                       for e in CORE_FIELDS}

    def close(self):
        self.crm.close()

    def list(self, entity):
        return self.crm.store.all(entity)

    def find(self, entity, **query):
        (k, v), = query.items()
        return [r for r in self.crm.store.all(entity)
                if str(r.get(k, "")).strip().lower() == str(v).strip().lower()]

    def create(self, entity, record):
        rec = {k: v for k, v in record.items() if k in self.crm.cols(entity)}
        rec.pop("id", None)
        try:
            return self.crm.add(entity, rec)
        finally:
            self.crm.store.commit()

    def update(self, entity, rid, record):
        rec = {k: v for k, v in record.items() if k in self.crm.cols(entity)
               and k not in ("id", "created_at")}
        try:
            return self.crm.update(entity, rid, rec)
        finally:
            self.crm.store.commit()

    def log_activity(self, activity):
        a = {k: v for k, v in activity.items() if k in self.crm.cols("activities")}
        try:
            return self.crm.add("activities", a)
        finally:
            self.crm.store.commit()
