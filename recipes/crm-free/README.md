# Recipe: a free CRM your agent runs

A small CRM for the people you sell to: contacts, companies, deals, activities, tasks and tags. It is one Python file (standard library only), its data is a SQLite file or a folder of spreadsheets, and it costs nothing. Your agent drives it from the command line. A person can open it in Excel or Google Sheets.

**Why.** Most small businesses do not need a $50-per-seat CRM. They need to remember who they talked to, what happened, and what to do next, and for outreach they need to know what worked. A CRM the agent can read and write directly, with the numbers in a file you own, does that. When you outgrow it, export CSV and import it anywhere (see "Swap it later").

- **Tier:** free (you do it yourself with your own agent); do-with-us (we sit in on the pipeline and custom fields); do-for-you (we set it up, import your lists and connect your mail).
- **Time:** about 5 minutes.
- **Money:** $0. No account, no subscription, no network calls.
- **Hardware:** none. Any machine with Python 3.9 or newer (tested on 3.11).

## Setup in 5 minutes

```bash
cd recipes/crm-free
export CRM_HOME=~/.local/share/crm-free      # the default; data stays OUTSIDE git
python3 crm.py init                           # makes the folder and crm.config.json
python3 crm.py add company --set name="Example Roofing" --set domain=example-roofing.test
python3 crm.py add contact --set name="Pat Sample" --set email=pat@example-roofing.test --set title=Owner
python3 crm.py log-activity --kind email --contact pat@example-roofing.test \
    --subject "Intro" --campaign intro-1 --outcome sent
python3 crm.py --json find contacts pat
```

Tell your agent: "Our CRM is `python3 recipes/crm-free/crm.py`. Use `--json`. Log every outreach as an activity with its outcome." Put that line in your agent's rules file.

## Storage: SQLite or spreadsheets

Set `"storage"` in `$CRM_HOME/crm.config.json`:

| Mode | Where | Good for |
|---|---|---|
| `sqlite` (default) | `$CRM_HOME/crm.sqlite` | Speed, safe writes, thousands of rows |
| `csv` | `$CRM_HOME/sheets/<table>.csv`, one sheet per table | A person who wants to open and edit it in Excel or Google Sheets |

CSV mode writes UTF-8 with a byte-order mark so Excel reads accents correctly. Columns you add by hand in a spreadsheet are kept, not dropped. Close the file in Excel before the agent writes, or the spreadsheet's copy wins.

**Optional: Google Sheets sync.** Not built in; it is two commands you run on a schedule if you want it. In CSV mode, `rclone copy "$CRM_HOME/sheets" gdrive:CRM-sheets` pushes the folder to Drive, and Drive can open each CSV as a Sheet (the `--drive-import-formats csv` flag converts on upload; to verify against your rclone version). A Sheets API sync is the same idea with a service account you create and keep in your vault. One direction at a time: decide which copy is the master, or two editors will overwrite each other.

## Tables

| Table | Key columns |
|---|---|
| contacts | name, email, phone, title, company_id, source, owner, status, notes |
| companies | name, domain, industry, size, website, phone, notes |
| deals | title, contact_id, company_id, stage, amount, currency, close_date, status, notes |
| activities | kind (call/email/meeting/note), contact_id, company_id, deal_id, subject, body, **outcome**, campaign, occurred_at |
| tasks | title, contact_id, deal_id, due_date, done, notes |
| tags | tag, entity, entity_id |

Every row also has `id`, `created_at`, `updated_at`. Pipeline stages come from `pipeline_stages` in the config; change them any time.

## Custom fields (no code change)

Either edit `custom_fields` in `crm.config.json` (see `crm.config.example.json`), or run:

```bash
python3 crm.py field-add contacts lead_score --type integer     # text (default), integer, real
python3 crm.py add contact --set email=a@example.test --set lead_score=7
python3 crm.py import-csv contacts list.csv --add-unknown       # unknown columns become custom fields
```

SQLite gets a real new column; CSV gets a new sheet column. Names are lowercase letters, digits and `_`.

## Commands

Add `--json` for JSON output (an agent should always). Exit codes: 0 ok, 2 bad input, 3 duplicate.

| Command | What it does |
|---|---|
| `add <table> --set k=v ... [--upsert]` | New record. Refuses a duplicate email / domain / deal title unless `--upsert` |
| `find <table> [text] [--where k=v] [--tag t]` | Search; text matches any field |
| `update <table> <id-or-email-or-domain-or-title> --set k=v` | Change a record. Moving a deal to `won` or `lost` sets its status |
| `log-activity --kind email --contact <ref> [--deal <ref>] [--outcome ...] [--campaign ...]` | Log a call, email, meeting or note |
| `outcome <activity-id> <outcome>` | Record what happened later (opened, replied, bounced...) |
| `outcomes [--campaign c] [--kind email]` | Counts and rates per outcome and campaign |
| `list-due [--days N]` | Open tasks due by then, and open deals whose close date has come |
| `pipeline` | Deal count and amount per stage, in pipeline order |
| `import-csv <table> <file> [--map "Their Header=our_field"] [--key field] [--add-unknown]` | Upsert rows from any CSV. Headers are matched by name (case and spaces ignored) |
| `export-csv <table> <file>` or `export-csv --all <folder>` | Plain CSV, one per table |
| `dedupe <table> [--merge]` | Find duplicates (contacts by email, companies by domain or name, deals by title); `--merge` keeps the oldest, fills its blanks, repoints activities, tasks, deals and tags |
| `tag <table> <ref> <tag> [--remove]` | Tag a record |
| `field-add <table> <name> [--type]` | Add a custom field |
| `backup <folder>` | A dated copy of the data and config |

`<ref>` for a contact is its id or email; for a company its id, domain or name; for a deal its id or title.

## The feedback loop (outreach outcomes)

A cold-email or sales workflow that runs without feedback is guessing. Every outreach activity carries an `outcome`: `sent`, `opened`, `replied`, `bounced`, `spam`, `unsubscribed`, `won` or `lost` (change the list in the config). Record the best outcome the contact reached.

- `outcome <activity-id> replied` as results arrive (from your mail tool's reports or the inbox the agent reads).
- `outcomes --campaign intro-1` gives counts and rates, and `pending_outcome` shows activities nobody has followed up on. Review it weekly and change the next batch based on it.
- **Protective effects:** `bounced`, `spam` or `unsubscribed` flips the contact's status to `do_not_contact`. Your sending workflow must skip those contacts. A `won` or `lost` outcome on an activity with a deal closes the deal.

## Privacy and backup

- **The data is not in git.** The default folder is `~/.local/share/crm-free`, outside any repo. This recipe's `.gitignore` also covers the data files in case you point `CRM_HOME` inside a repo. It holds real people's details: never commit it, paste it into a chat, or put it in a shared folder.
- **Back it up:** `python3 crm.py backup ~/crm-backups` makes a dated copy (SQLite uses a safe online backup). Run it nightly from cron or a timer, then copy the folder to storage you control (see [`../drive-for-big-files/`](../drive-for-big-files/)), preferably encrypted. Test a restore once: copy `crm.sqlite` (or `sheets/`) back into `CRM_HOME`.
- **Respect opt-outs.** Keep an unsubscribe in every message, honour it within the legal window for your country, and never re-add a `do_not_contact` contact. This is a tool, not legal advice.

## Swap it later

1. `python3 crm.py export-csv --all ~/crm-export` gives `contacts.csv`, `companies.csv`, `deals.csv`, `activities.csv`, `tasks.csv` and `tags.csv`.
2. Import those into any CRM's CSV importer (most take contacts, companies and deals).
3. Or keep both: [`../crm-connectors/`](../crm-connectors/) puts a paid CRM behind the same interface and syncs two ways, dry run first.

## Tests

`tools/run-tests` (24 tests, both storage modes, fake data only).

See also [`docs/dogfood.md`](docs/dogfood.md): how the owner of a Your AI Business repo runs their own sales lists in it.
