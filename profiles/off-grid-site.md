# Profile D: off-grid site

## Intake answers (short)

A farm, workshop or remote site. Poor or no internet. Equipment on site.

## What it is meant to get

> **How to read "What it gets".** Each line is tagged. **Shipped** means it is in this repo today. **Recipe, not built**
> means a written recipe or plan exists but no tool does it for you yet. **Planned** means we intend it and have not
> written it. Nothing tagged "recipe" or "planned" is something the setup does for you today.

- **Recipe, not built.** Owned hardware (a Linux box or a workstation with one or two GPUs, on a UPS). No cloud box required; the internet is
  optional.
- **Planned.** A local-model agent (preview: models and speeds per hardware **to be confirmed** by a real run).
- **Planned.** Offline-first file indexing over the site's own documents and an openly licensed reference library (which libraries
  are openly licensed: **to be confirmed**).
- **Planned.** A read-only connector to a home-automation system (sensor states and alerts), and a UPS status check
  (`tools/aios-doctor` does not check a UPS today).
- **Planned.** A local recovery path: the machine restarts and rolls back by itself. Today you can run `tools/aios-doctor` and restore from your repo by hand.

## What it doesn't get

- Actions on equipment in the first version. The agent never gets a direct switch on safety equipment; limits live in
  the device firmware.
- A cloud dependency.
- "The same assistant offline". The honest promise is routine work offline and heavy reasoning when the link is up.
