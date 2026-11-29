# Morning plan from the to-do tree

> **Not ready yet.** It returns after 3 fresh runs in a row that pass, judged from the files and the database by someone other than the agent that ran it. Its command is not installed. Read the Proof before you try it.

## What it does

Reads your goals, your to-do lists and what is waiting on you, and gives you a short plan for today: your top three, what the agent will take, and one-line asks for you. It writes the plan to `docs/morning/<date>.md` and starts nothing until you say so.

## What it needs

Files in this repo only (`todo/`, `docs/needs-owner.md`, `docs/jobs.md`). Optional: a CRM from `recipes/crm-free/` (adds a "follow-ups due" line).

## The sign-in step

None beyond signing in to your harness (done by `install.sh`'s last step).

## Cost

$0 beyond your AI plan. About one short session a day.

## Tier

Free, do it yourself.

## Free forever, and swap-in

Free forever: plain Markdown and git; nothing to swap. Swap-in: any harness that reads `AGENTS.md` (the section below).

## Proof

**Proof (re-run 2026-11-28, made-up data): one step FAILED.** A fresh AI agent followed the corrected instruction file step by step. It had not seen the first run, and the result was checked against the files, not against its own report. Input: a made-up example bakery with 2 owner tasks, 1 agent task, 2 goals (the second with nothing queued), 2 needs-owner rows and 2 live facts (one 58 days old). No CRM was set up in this re-run. The real output (saved as `docs/morning/2026-11-28.md`, trimmed):

```
Top three for the owner
1. Choose subscription price A or B: reply "A" or "B" (10 min; unblocks the price list).
2. Pay the Harbor Oven Repair invoice from the bakery bank site (open since 2026-11-20).
3. Taste-test the new rye loaf, then add a yes/no to docs/needs-owner.md (20 min).
The agent will take today
1. Draft the holiday newsletter [...] Project: todo/projects/subscription-launch.md
2. NEW: Draft a short weekly-subscription offer blurb [...] Project: todo/projects/subscription-launch.md
3. NEW: Draft a brief for the web designer [...] Project: todo/projects/subscription-launch.md
Waiting on others
- Sign-up page, blocked on the web designer since 2026-11-12 (no last-checked date in the files; this is the date blocked).
Stale
- Payment link "Crumb deposit": last verified 2026-10-01 (58 days old).
Follow-ups due
- Skipped: no CRM set up (no CRM_HOME).
```

- **Failed:** the spare slots. The instruction says to fill them toward the highest goal with nothing queued, which was goal 2. Both new tasks went to goal 1's project, which already had one. The agent reported that nothing failed.
- **Small miss:** it printed a follow-ups line where the instruction says to skip the line.
- **Worked:** the owner's top three, the date rule for waiting items, the stale row, marking new tasks as new, and starting nothing.
- **What the first run broke (same day):** the old text only covered an empty agent list, and gave no date rule for waiting items. Only the second of those two fixes is proven.

## Install

Not installed, on purpose. The instruction is kept in `command.md` (and `AGENTS.section.md` for other harnesses) so you can read it, test it and improve it.
