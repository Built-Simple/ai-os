"""Stubs for CRMs we have not built yet. Each names its auth, the first
endpoints to wire up, and what to check. Fill in list/find/create/update/
log_activity (see hubspot_adapter.py for the pattern) and add a fake-server test."""
from adapter import CRMAdapter, NotImplementedConnector, CORE_FIELDS


class _Stub(CRMAdapter):
    label = ""
    todo = ""

    def __init__(self, **cfg):
        self.cfg = cfg
        self.fields = CORE_FIELDS

    def _no(self, *a, **k):
        raise NotImplementedConnector(
            "%s connector is a stub. TODO: %s See CONNECTORS.md." % (self.label, self.todo))

    list = find = create = update = log_activity = _no


class PipedriveAdapter(_Stub):
    name, label = "pipedrive", "Pipedrive"
    todo = ("API token (header x-api-token) or OAuth app; REST /v1 or /api/v2 persons, "
            "organizations, deals, activities; map stage -> stage_id via /stages. ")


class ZohoAdapter(_Stub):
    name, label = "zoho", "Zoho CRM"
    todo = ("OAuth (self-client) refresh token -> access token; data-centre domain "
            "(.com/.eu/.in...); /crm/v2 Contacts, Accounts, Deals, Calls/Events/Notes. ")


class SalesforceAdapter(_Stub):
    name, label = "salesforce", "Salesforce"
    todo = ("Connected app + OAuth client-credentials or JWT; instance URL; REST "
            "/services/data/vXX.X/sobjects Contact, Account, Opportunity, Task; SOQL for find. ")


class GoHighLevelAdapter(_Stub):
    name, label = "gohighlevel", "GoHighLevel"
    todo = ("Private integration token or OAuth; locationId; contacts, opportunities "
            "(pipelineId + pipelineStageId), notes/tasks endpoints. ")


class NotionAdapter(_Stub):
    name, label = "notion", "Notion as a CRM"
    todo = ("Internal integration token shared with the databases; database ids for "
            "contacts/companies/deals; property types (title, email, select, number) "
            "differ from plain text, so map them. ")


STUBS = {c.name: c for c in (PipedriveAdapter, ZohoAdapter, SalesforceAdapter,
                             GoHighLevelAdapter, NotionAdapter)}
