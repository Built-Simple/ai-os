# Your AI Business, a Built Simple product

**Made for people who want to take their AI past the app.**

Your AI Business is a home for your AI agents, automations and files. Your rules, your
memory and your to-dos live in a repo you own, in plain Markdown, so any agent
you point at it starts the day knowing who it works for, what it must never do
and what is next. You add whatever you want, whenever you want.

This repo is the free template. It is the method, written down: how to give an
agent rules, a memory, a to-do list, a place to record facts that go stale, and
a way to hand work over without losing it. It was written new from the
method; nobody's files are in it.

> **Status: preview.** Our own setup used this method before this repo was written. The
> install script and the doctor were tested twice in a row, each time in a fresh
> temporary home folder on Linux, with a stand-in for GitHub and never against the
> real one (see `docs/install-test.md`, 2026-11-28); macOS is untested. On plain
> Windows, `bootstrap.ps1` installed and undid itself twice on a Windows 11 PC as a
> normal user without signing in (2026-12-07); its sign-ins are untested. Expect rough edges and check each step yourself.

**Start here: [GETTING-STARTED.md](GETTING-STARTED.md).**

## What's in here

- `recipes/` - step-by-step setups, nine of them: `agent-email/` (a mailbox for the agents), `new-employee-accounts/` (open accounts like a
  new hire), `git-as-bus/` (the repo as shared memory and message bus, with a hand-off tool), `drive-for-big-files/` (Drive or any rclone
  remote for media and backups, with verified copies), `crm-free/` (a free CRM your agent runs), `crm-connectors/` (HubSpot, Airtable and
  others behind one interface), `reorder-check/` (a weekly supply-order check that never buys anything), `remote-control/` (Claude Code that
  comes back after a crash; stand-ins on Linux only) and `supplier-catalog-mcp/` (a supplier catalogue your agent can search).
- `templates/` - starter `CLAUDE.md` and `AGENTS.md`, and how to keep the rules
  files of several agent programs as one source. You or your agent write each file.
- `method/` - how memory, the to-do tree and live facts work.
- `memory/` - the memory folder, with three made-up examples and an index.
- `todo/` - the goal -> project -> sub-project -> task skeleton.
- `docs/` - live facts, jobs and needs-owner files, plus postmortem, runbook
  and plan templates.
- `lessons/` - the v0.1 lessons pack: 20 short lessons on running agents safely.
- `guide/` - the free course your own agent takes you through: the trunk, lessons 0.1 to 4.4, each with a check that has to pass (`tools/guide`), then ten branches (B to K) of principles and practice that you read and do with your agent, with no check.
- `setup/` and `profiles/` - the intake questions and four example profiles.
- `install.sh` and `tools/aios-doctor` - the one install command, and a plain-words health check.
- `workflows/` - starter workflows: none is ready yet. Five are in `not-ready-yet/`, each with a Proof that says what went wrong.
- `tools/run-tests` - runs every test suite (root `tests/` and each recipe) and fails on an empty run, an all-skipped run, or a missing runner or package. Run it before you open a PR to this repo (first `python3 -m pip install pytest` and each `recipes/*/requirements.txt`; without them it fails and names the package). The suites test the template as it ships: in your own repo, once you use it, some will fail, and that says nothing about your repo (`tools/aios-doctor` is the check for that).
- `experiments/` - things we tried and what happened, the failures too, grouped by what you want to do. Written by `tools/build-experiments` from one data file.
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
