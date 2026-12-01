# AI OS, a Built Simple product

**Made for people who want to take their AI past the app.**

AI OS is a home for your AI agents, automations and files. Your rules, your
memory and your to-dos live in a repo you own, in plain Markdown, so any agent
you point at it starts the day knowing who it works for, what it must never do
and what is next. You add whatever you want, whenever you want.

This repo is the free template. It is the method, written down: how to give an
agent rules, a memory, a to-do list, a place to record facts that go stale, and
a way to hand work over without losing it. It is a clean-room copy of the
method, not of anyone's content.

> **Status: preview.** Our own setup used this method before this repo was written. The
> install script and the doctor were tested twice in a row on a throwaway Linux
> container with stand-in tools (see `docs/install-test.md`, 2026-11-28); macOS
> and native Windows are untested. Expect rough edges and check each step yourself.

**Start here: [GETTING-STARTED.md](GETTING-STARTED.md).**

## What's in here

- `recipes/` - step-by-step setups for your own agents: `agent-email/` (a mailbox for the agents) and `new-employee-accounts/` (open accounts like a new hire).
- `templates/` - starter `CLAUDE.md` and `AGENTS.md` (and how other harness
  files are generated from one source).
- `method/` - how memory, the to-do tree and live facts work.
- `memory/` - the memory folder, with three made-up examples and an index.
- `todo/` - the goal -> project -> sub-project -> task skeleton.
- `docs/` - live facts, jobs and needs-owner files, plus postmortem, runbook
  and plan templates.
- `lessons/` - the v0.1 lessons pack: 20 short lessons on running agents safely.
- `guide/` - the free course your own agent takes you through: lessons 0.1 to 3.3, each with a check that has to pass (`tools/guide`). Part 4 and the branches aren't written yet.
- `setup/` and `profiles/` - the intake questions and four example profiles.
- `recipes/` - step-by-step recipes: `git-as-bus/` (the repo as shared memory and message bus, with a hand-off tool) and `drive-for-big-files/` (Drive or any rclone remote for media and backups, with verified copies).
- `recipes/crm-free/` and `recipes/crm-connectors/` - a free CRM your agent runs (SQLite or spreadsheets, custom fields, outcome feedback), and connectors that put HubSpot, Airtable and others behind one interface with a dry-run two-way sync.
- `recipes/reorder-check/` - a set-and-forget weekly supply-order check: flags price jumps, odd quantities, missing items and duplicates, and never buys anything.
- `recipes/remote-control/` - Claude Code that comes back after a crash or reboot (a user-level systemd unit), a health check that restarts only a dead process, and a rescue session you open from your phone. Tested with stand-ins on Linux; macOS untested.
- `install.sh` and `tools/aios-doctor` - the one install command, and a plain-words health check.
- `workflows/` - starter workflows: none is ready yet. Five are in `not-ready-yet/`, each with a Proof that says what went wrong.
- `tools/run-tests` - runs every test suite (root `tests/` and each recipe) and fails on an empty run, an all-skipped run, or a missing runner or package. Run it before you open a PR to this repo. The suites test the template as it ships: in your own repo, once you use it, some will fail, and that says nothing about your repo (`tools/aios-doctor` is the check for that).
- `tool-library/` - every tool we tried, with the verdict (keep, maybe, dropped) and what we learned, dropped ones included. Start at `tool-library/index.md`.
- `connectors.md` - pointers to install the tools you will want, with links to
  their own docs. Nothing is copied.

## What this is not

It is not an app, and it is not compliance advice. Running without a security
boundary means an agent with a shell can reach any key that is not kept out of
its reach. The lessons pack explains how to limit that.

## Get involved

Questions: open an issue.

## License

MIT. See `LICENSE`.
