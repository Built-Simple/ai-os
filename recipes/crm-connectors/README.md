# Recipe: CRM connectors (swap the free CRM for a paid one, or run both)

One adapter interface in front of every CRM, so the free CRM ([`../crm-free/`](../crm-free/)) and a paid one are interchangeable. Your agent talks to the interface; which CRM is behind it is a config choice. This is the "easy to swap" rule applied to sales tools.

- **Tier:** free (you wire it with your own agent); do-with-us (we map your fields and read the dry run with you); do-for-you (we connect, test and monitor it).
- **Time:** 30 to 60 minutes per CRM, mostly getting the token.
- **Money:** $0 for the code. Each CRM has its own price; HubSpot and Airtable have free tiers (check current limits).
- **Needs:** [`../crm-free/`](../crm-free/) next to this folder (or set `CRM_FREE_DIR`). Python 3.9+, standard library only.

## Status of each connector

| CRM | Status | Auth | Notes |
|---|---|---|---|
| Free CRM | **real**, tested | none (local file) | `free_adapter.py`; carries custom fields too |
| HubSpot (free tier) | **real**, tested against a fake server | private-app token in `HUBSPOT_TOKEN` | contacts, companies, deals, activity logging. Not yet run against live HubSpot |
| Airtable | **real**, tested against a fake server | personal access token in `AIRTABLE_TOKEN` + base id | a base shaped like the free CRM |
| Pipedrive | stub (TODO) | API token or OAuth | `stub_adapters.py` |
| Zoho CRM | stub (TODO) | OAuth self-client | `stub_adapters.py` |
| Salesforce | stub (TODO) | connected app + OAuth | `stub_adapters.py` |
| GoHighLevel | stub (TODO) | private integration token or OAuth | `stub_adapters.py` |
| Notion as a CRM | stub (TODO) | integration token | `stub_adapters.py` |

Details per CRM (auth, vault entry, MCP servers, rate limits, field mapping): [`CONNECTORS.md`](CONNECTORS.md). Everything there marked **to verify** came from memory and was not checked against the vendor's current docs: check it first.

## The interface

Records are plain dicts in the free CRM's schema, with `id` (the id in that system) and `updated_at`. Entities: `contacts`, `companies`, `deals`.

```python
a = load_adapter("hubspot", {"token_env": "HUBSPOT_TOKEN"})
a.list("contacts")                     # or a.list_contacts()
a.find("contacts", email="pat@x.test") # exact, case-insensitive, one field
a.upsert("contacts", {"name": "Pat Sample", "email": "pat@x.test"})   # match by id, else natural key (email / domain / title), else create
a.log_activity({"kind": "email", "subject": "Intro", "outcome": "replied", "contact_id": "<their id>"})
```

To add a CRM: subclass `CRMAdapter` (`list`, `find`, `create`, `update`, `log_activity`, plus a `fields` map of what it can carry), copy the pattern in `hubspot_adapter.py`, and write a fake-server test like the ones in `test_recipe.py`.

## Setup (HubSpot as the example)

1. Create the credential (see `CONNECTORS.md`) and put it in your vault as its own item, named for the agent that uses it, the way a new hire gets their own login. Never in a repo, chat or config file.
2. Make your agent's launcher export it: `HUBSPOT_TOKEN` is read from the environment only.
3. `cp connectors.example.json "$CRM_HOME/connectors.json"` and edit the stage map to your pipeline. The config names environment variables; it never holds a secret. `connectors.json` is git-ignored.
4. **Dry run:** `python3 sync.py --b hubspot`. Read every line.
5. **Apply:** `python3 sync.py --b hubspot --apply`.

## Sync: two-way, last-write-wins, dry-run by default

`sync.py --a free --b <crm> [--entities contacts,companies,deals] [--apply] [--json]`

- **Pairing.** Records pair by a remembered id map (`sync-state-<a>-<b>.json`, in `$CRM_HOME`), the first time by natural key: email for contacts, domain for companies, title for deals. Unpaired records are created on the other side.
- **Which fields.** Only fields both CRMs can carry. References (a contact's company, a deal's contact) are translated between each system's ids.
- **Conflicts.** If only one side changed since the last sync, that side wins, whatever the clocks say. If both changed, the **newer `updated_at` wins** and the line is marked `conflict`. A tie goes to side A (the free CRM). Clock skew between systems can pick the wrong winner, so read conflicts in the dry run.
- **No deletes.** A record deleted on one side comes back from the other. Delete in both places by hand.
- **Activities are not synced.** Log them where they happen with `log_activity`, or import the free CRM's `activities.csv`.
- **One bad record does not stop the run.** It is listed under `errors`, and the exit code is 1.
- Whole-record last-write-wins can overwrite a field someone just added on the other side. That is the cost of a rule simple enough to predict. Do the first sync from a backup (`crm.py backup`).

## Tests

`tools/run-tests` (20 tests). They start a fake HubSpot and a fake Airtable on localhost, so nothing touches a real service, and use fake data only. Run a connector against a real account only after reading its dry run.
