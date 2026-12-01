# AGENTS.md

<!-- Template for harnesses that read AGENTS.md. The rules are the same as CLAUDE.md. Do not fork them. -->

Rules for <OWNER>'s agents at <BUSINESS> live in one source. This file is generated from it. If you are an agent
reading this, load these in order and follow them as written:

1. `CLAUDE.md` (the full rules; the same text applies to you whatever your harness).
2. `docs/live-facts.md`, `memory/MEMORY.md`, `todo/README.md`, `docs/jobs.md`, `docs/needs-owner.md`.

Short version, in case the long one is not loaded:

- Work in your lane; ask <OWNER> for advice, money, logins or their word to a person.
- Never read, print or store a secret value. No tool that uses it unread? Stop and ask. Never put one in git, chat or logs. Before removing one you find, follow "Removing a secret you find" in `lessons/04-the-agent-never-holds-secret-values.md`: it may be the only copy.
- If a permission is refused, stop and add it to `docs/needs-owner.md`. Do not get the same result another way.
- Anything public is a draft first.
- Date every claim; mark history instead of deleting it; open a hand-off id before asking another agent to act.
- Start searches in a named folder, never at `/`.

## Workflows

No starter workflow is ready yet. When one is, it is listed here: open its `AGENTS.section.md` and follow it. Anything under `workflows/not-ready-yet/` is not ready: do not run it unless the owner asks for it knowing that. Approval words: **send**, **revise**, **drop**.

Harness notes: <HARNESS_NOTES: where this harness differs, for example how it loads tools; keep rules out of here>
