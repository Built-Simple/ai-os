# Connector notes

Written 2026-11-23 **without web access**. Anything marked **(to verify)** is from memory: check the vendor's current docs, pricing and limits before relying on it. Credentials: create one per agent, store it in your vault as its own item (the "new employee" rule: its own login, its own revocation), never reuse the owner's login, and prefer the narrowest scopes.

## Field mapping (free CRM -> each CRM)

| Free CRM | HubSpot | Pipedrive | Zoho CRM | Salesforce | GoHighLevel | Airtable | Notion |
|---|---|---|---|---|---|---|---|
| contacts.name | firstname + lastname | Person name | First_Name + Last_Name | Contact FirstName + LastName | firstName + lastName | `name` | title property |
| contacts.email | email | email | Email | Email | email | `email` | email property |
| contacts.phone | phone | phone | Phone | Phone | phone | `phone` | phone property |
| contacts.title | jobtitle | job_title | Title | Title | (custom field) | `title` | text |
| contacts.company_id | associatedcompanyid (to verify) | org_id | Account_Name (lookup) | AccountId | companyName / custom | `company_id` | relation |
| companies.name / domain | name / domain | Organization name / (custom or website) | Account_Name / Website | Account Name / Website | business name / website | `name` / `domain` | title / url |
| deals.title | dealname | Deal title | Deal_Name | Opportunity Name | opportunity name | `title` | title |
| deals.stage | dealstage (id; see `stage_map`) | stage_id | Stage | StageName | pipelineStageId | `stage` (text) | select |
| deals.amount | amount | value | Amount | Amount | monetaryValue | `amount` | number |
| deals.close_date | closedate | expected_close_date | Closing_Date | CloseDate | (custom) | `close_date` | date |
| activity kind email / call / meeting / note | emails / calls / meetings / notes objects | Activities (type) / Notes | Calls, Events, Notes | Task or EmailMessage | notes / tasks / conversations | `activities` table | page in an activities database |
| activity outcome | appended to the body as `[outcome: x]` (no native field) | note or custom field | custom field | custom field | tag or custom field | `outcome` | select |
| tags | (not synced) | labels | tags | (custom) | tags | (not synced) | multi-select |

The "Free CRM" column is the schema in [`../crm-free/README.md`](../crm-free/README.md). Statuses not natively present are not synced; custom fields sync only between two free CRMs or where the adapter lists them (`extra_fields` for Airtable).

## HubSpot (free tier) - REAL

- **Auth:** a private-app access token (Settings, Integrations, Private Apps) with read and write scopes on contacts, companies and deals (to verify exact scope names: `crm.objects.contacts.write` etc.). Sent as `Authorization: Bearer`. For something other than your own account, an OAuth app. Vault item: "HubSpot private app token (agent)". Env var: `HUBSPOT_TOKEN`.
- **MCP server:** HubSpot has published an official MCP server (to verify its name, hosting and whether it is read-only); the adapter does not need it.
- **Rate limits:** private apps have a burst limit per 10 seconds and a daily cap that depends on the plan (to verify the numbers; around 100 requests per 10 s on the free tier from memory). The adapter spaces calls 0.11 s apart and retries 429 using `Retry-After`.
- **Endpoints used (to verify):** `GET/POST /crm/v3/objects/{contacts|companies|deals}`, `POST .../search` (filter `EQ`), `PATCH .../{id}`, and engagement objects `notes|calls|emails|meetings` with an association type id to the contact (202, 194, 198, 200 from memory).
- **Known gaps:** a deal's contact and company links need the associations API (not wired); a contact's company uses the `associatedcompanyid` property (to verify it is writable). Deal stages are ids: edit `stage_map` for your pipeline; unmapped stages pass through unchanged. Free-tier object limits and which properties are available vary (to verify).

## Airtable - REAL

- **Auth:** a personal access token with `data.records:read`, `data.records:write` (and `schema.bases:read`), limited to one base. Vault item: "Airtable token (agent)". Env var: `AIRTABLE_TOKEN`. Base id (`app...`) goes in `connectors.json`; it is an identifier, not a secret.
- **Shape:** tables `contacts`, `companies`, `deals`, `activities` whose column names match the free CRM's. Make it by importing `crm.py export-csv --all`. Add a text column `updated_at` to each table: the adapter writes it, and sync uses it for last-write-wins (Airtable has no per-record modified time unless you add a field).
- **MCP server:** community Airtable MCP servers exist (to verify which are maintained); not needed here.
- **Rate limits:** about 5 requests per second per base, then HTTP 429 and a wait (to verify). The adapter spaces calls 0.21 s apart and retries. Free-plan record caps apply (to verify).
- **Gaps:** `company_id` / `contact_id` are plain text in this shape, not Airtable linked records; sync translates them between systems.

## Pipedrive - STUB

- **Auth:** a personal API token (header `x-api-token`) from the user's personal preferences, or an OAuth app. Vault: "Pipedrive API token (agent)". (to verify)
- **MCP:** unknown whether an official server exists (to verify); community ones may.
- **Limits:** token-based daily budget scaled by plan plus per-second burst limits (to verify).
- **TODO to build:** persons, organizations, deals, activities, stages; `stage` <-> `stage_id`; find via `/persons/search`.

## Zoho CRM - STUB

- **Auth:** OAuth 2.0 "self client": client id and secret, then a refresh token that mints short-lived access tokens; accounts live in a regional data centre and the API domain depends on it (.com, .eu, .in, ...). Vault: client id, secret and refresh token as one item. (to verify)
- **MCP:** Zoho has announced MCP offerings (to verify).
- **Limits:** credit-based daily API limits scaled by edition (to verify).
- **TODO to build:** `/crm/v2` Contacts, Accounts, Deals, Calls, Events, Notes; Search API by email.

## Salesforce - STUB

- **Auth:** a connected app (or "external client app", to verify) with OAuth client-credentials or JWT bearer flow, with the instance URL. A free Developer Edition is the safe place to test. Vault: consumer key and secret as one item.
- **MCP:** Salesforce has announced hosted MCP servers (to verify availability and cost).
- **Limits:** a rolling 24-hour API request allowance by edition and licence count (to verify).
- **TODO to build:** REST `/services/data/vXX.X/sobjects` Contact, Account, Opportunity, Task; SOQL for `find`; `StageName` mapping.

## GoHighLevel - STUB

- **Auth:** a private integration token scoped to a location (sub-account), or an OAuth app; needs the `locationId`. Vault: "GoHighLevel token (agent)". (to verify)
- **MCP:** an official MCP server may exist (to verify).
- **Limits:** burst and daily limits per app per location, roughly 100 per 10 s and 200,000 a day from memory (to verify).
- **TODO to build:** contacts, opportunities (needs `pipelineId` and `pipelineStageId`), notes and tasks; companies are a field on a contact, not a record, so the adapter must synthesize them.

## Notion as a CRM - STUB

- **Auth:** an internal integration secret; each database must be shared with the integration. Vault: "Notion integration token (agent)". Database ids go in config.
- **MCP:** Notion publishes an official MCP server (to verify).
- **Limits:** about 3 requests per second on average (to verify).
- **TODO to build:** three databases (contacts, companies, deals); property-type mapping (title, email, phone, number, select, date, relation) instead of plain text; `last_edited_time` serves as `updated_at`.
