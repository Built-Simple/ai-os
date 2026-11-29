# Profiles

A profile is a set of choices made from the intake answers (`setup/intake.md`). Four examples are here. They are
starting points, not products: change them to fit.

| Profile | For | File |
|---|---|---|
| A. Clinic with health data | A small practice with regulated data | `clinic-regulated.md` |
| B. Content business | Marketing and content, nothing regulated | `content-business.md` |
| C. Solo personal | One person's life and household | `solo-personal.md` |
| D. Off-grid site | A farm, workshop or remote site | `off-grid-site.md` |

## How a profile maps to choices

| Choice | Picked by | Example rule |
|---|---|---|
| Agent harness | Accounts, preference, data | Claude Code by default; another harness when you already use it, marked preview; for regulated data, only a harness and endpoint inside your own agreement |
| Model provider and endpoint | Data, rules, accounts | Regulated data uses only a provider and endpoint covered by your signed agreement; anything outside it (for example a batch or beta endpoint, if your agreement excludes it) is switched off |
| Memory and index store | Data, where it runs | Local only when data is regulated; no sync of regulated content to a cloud drive or mail unless your agreement covers those services |
| Connectors | Accounts, rules | Only connectors whose vendor is covered for that data; others off or limited to non-regulated folders |
| Pathways (optional modules) | Use cases | Content, site and render pathways only where the use cases call for them |
| Hardware and GPU | Where it runs, budget | A small cloud server, a machine you own, or owned hardware with GPUs; GPU only for render work |
| Logging and encryption | Rules | Names-only logs always; for regulated profiles an audit log of every agent access to regulated folders, encryption at rest and on backups, and the retention you set |
| Approval rules | Risk tolerance | Draft-first everywhere it faces a person outside the business; tighter where you ask |
