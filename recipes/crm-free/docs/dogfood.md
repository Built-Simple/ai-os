# Dogfood note: running our own sales in the free CRM

How the owner's own Your AI Business repo uses this recipe. Written 2026-11-23. **No data is in this repo.** The lists named below live only in the owner's private data folder.

## What goes in

Two lists, kept in one CRM and told apart by tag:

| List | Tag | Where it comes from | Pitch |
|---|---|---|---|
| Founding-customer prospects | `founding-customer` | The owner's research sheet and the agents' own lookups | The first paying customers of Your AI Business, at founding terms |
| AI-hardware sellers | `hardware-seller` | Vendor and reseller lists (builders of local-AI machines, refurbishers, small system integrators) | A partner or reseller conversation: they ship machines, we supply the setup |

Companies go in `companies` (domain is the key), people in `contacts`, one deal per live conversation in `deals`. Segments (niche, region, source list) are tags or custom fields, for example `source_list` and `segment` added with `field-add`.

## First load (done by the agent, outside git)

```bash
export CRM_HOME=/path/outside/any/repo/crm-data      # private folder, backed up nightly
python3 crm.py field-add contacts source_list
python3 crm.py field-add contacts segment
python3 crm.py import-csv companies prospects-companies.csv --add-unknown
python3 crm.py import-csv contacts prospects-contacts.csv --map "Email Address=email" --add-unknown
python3 crm.py dedupe contacts --merge
for id in $(python3 crm.py --json find contacts --where source_list=founding --limit 0 | python3 -c "import json,sys;print(*[r['id'] for r in json.load(sys.stdin)])"); do python3 crm.py tag contacts $id founding-customer; done
```

The source CSVs stay in the private folder too. Prospects' data is used only for the purpose it was collected for (outreach about this product), and anything sourced from a platform with terms against storing its content (for example review text from a map or review site) is not stored at all. Keep the fields to business facts a recipient would expect you to have.

## Daily loop

1. **Pick the batch.** `find contacts --where status=new --tag founding-customer --limit 25`. Skip `do_not_contact`.
2. **Send** with the outreach tool (see [`../../agent-email/`](../../agent-email/)). The agent writes the email so the recipient's own triage can read it in one pass: business and problem first, plain offer and price, one next step, an honest subject.
3. **Log each send:** `log-activity --kind email --contact <email> --subject "..." --campaign fc-batch-01 --outcome sent`.
4. **Log outcomes as they arrive:** `outcome <activity-id> opened|replied|bounced|spam|unsubscribed`. A reply that turns into a conversation gets a deal (`add deal`), then `update deals <title> --set stage=qualified` and so on. A close logs `won` or `lost`.
5. **Follow-ups:** `add task --set title="follow up" --set contact_id=<id> --set due_date=YYYY-MM-DD`; each morning the agent runs `list-due`.

## The weekly review (the feedback loop)

`outcomes` per campaign, reviewed weekly:

- reply rate, bounce rate and spam rate per batch, and per segment if the segment is in the campaign name (`fc-roofing-01`);
- if bounces or spam climb, pause sending and fix the list or the mailbox before sending more;
- if replies are low, change the first line or the offer for the next batch, and name the new campaign so the two can be compared;
- record what changed and the numbers in the agent's notes, with the date.

The rule behind this: a workflow that is not near-certain to be right on its own needs a real-world loop that pushes it up. Here the loop is the recorded outcome of every message.

## Backups and privacy

- Nightly `backup`, copied to storage the owner controls. Test a restore once.
- The data folder, the source CSVs and `connectors.json` are never committed. If an agent finds prospect data in a repo, it removes it from the working tree and tells the owner.
- If the owner later moves to a paid CRM, nothing changes for the agents: the connector for that CRM is configured, a dry-run sync is read, then applied (see [`../../crm-connectors/`](../../crm-connectors/)).
