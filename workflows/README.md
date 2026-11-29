# Starter workflows

**No starter is ready yet.** We ran all five on made-up data and checked the files and the database instead of the agents' own reports. Agents reported "nothing failed" when something had. None has met our bar, and we say why. The base, the recipes and the tool library do not depend on them.

A workflow is **set-and-forget** only when there is one right result and code checks it. No workflow on this page is: an AI agent decides what to do, so read what it did. **Made with you** ones also depend on your taste, so you teach them what good looks like.

None of them is wired for you ahead of time: the only wiring is signing in to your own accounts. Each README has what it needs, the exact sign-in step, cost, tier, free-forever and swap-in options, and its Proof.

## Ready

None yet.

## Not ready yet

Each returns after 3 fresh runs in a row that pass, judged from the files and the database by someone other than the agent that ran it. Their commands are not installed. The Proofs stay public: they show how an AI agent gets this wrong.

| Workflow | Kind | What went wrong (2026-11-28, made-up data) |
|---|---|---|
| [Inbox to tasks](not-ready-yet/inbox-to-tasks/README.md) | an agent decides | 2 of 3 runs passed; the third left its seen-list in git. Planted instructions were refused in all three. No real mailbox |
| [Morning plan from the to-do tree](not-ready-yet/morning-plan/README.md) | an agent decides | one step failed: it filled spare slots toward the wrong goal |
| ["Note this": into memory or the to-do list](not-ready-yet/note-this/README.md) | an agent decides | a to-do was not filed; it stated something nobody had told it |
| [Weekly review and memory tidy](not-ready-yet/weekly-review/README.md) | an agent decides | "apply" removed a password and stated something nobody had told it |
| [Follow-ups from the free CRM](not-ready-yet/crm-follow-ups/README.md) | made with you | drafts said things the CRM does not hold |

## How the files are laid out

- Ready: `workflows/<name>/.claude/commands/<name>.md` is the source. A copy sits in the repo's own `.claude/commands/` so Claude Code finds it. `workflows/<name>/AGENTS.section.md` is the same instruction for other harnesses, and `templates/AGENTS.md` lists it.
- Not ready: `workflows/not-ready-yet/<name>/command.md`. No command is installed and `templates/AGENTS.md` does not list it. `tests/test_workflows.py` fails if either changes.
- Approval words everywhere: **send**, **revise** or **drop**.
