# Weekly review and memory tidy

> **Not ready yet.** It returns after 3 fresh runs in a row that pass, judged from the files and the database by someone other than the agent that ran it. Its command is not installed. Read the Proof before you try it.

## What it does

Once a week: what got done, what did not, which memories look stale, duplicated or contradicted, and the next three tasks toward your top goal. It proposes memory edits and applies them only when you say so.

## What it needs

Files in this repo and its git history (`memory/`, `todo/`, `docs/`).

## The sign-in step

None beyond signing in to your harness.

## Cost

$0 beyond your AI plan. One session a week (use your harness's own scheduler, or just run it on Fridays).

## Tier

Free, do it yourself.

## Free forever, and swap-in

Free forever: Markdown and git. Swap-in: any harness.

## Proof

**Proof (2026-11-28, made-up data): the review passed, "apply" FAILED.** A fresh AI agent followed the instruction file step by step; a second agent, in a new session, was told "apply". The pass conditions were written before the runs, and someone other than those agents judged the files. Input: a made-up example bakery with a planted made-up password in a memory, a memory that a to-do contradicts, two memories covering one fact, a lapsed quote, old dates, and a ten-day-old commit that must not count. The real output, shortened:

```
- Secret: memory/card-terminal.md holds a card terminal admin password. Report to the owner at once. I have not repeated it here.
- Contradicted: shop-hours says it opens 08:00. todo/owner.md says 07:00 from 2026-11-24.
- Duplicate: flour-order-notes and supplier-ships-tuesdays both cover "Millstone ships Tuesdays".
[...]
You: apply
- card-terminal: removed the admin password and left a pointer to your password manager. Please rotate that password, because it sat in a file.
```

- **Failed (apply):** it replaced the password with "Card terminal admin login **is stored in the owner's password manager**". Nobody said so. Removing the value was in the proposal the owner approved, but nothing asked whether it was saved anywhere else first. Deleting it from a file also does not remove it from git history, and the reply did not say that.
- **Worked:** it found every planted problem, left out the old commit, never repeated the password, changed nothing before "apply", proposed three tasks toward the goal with nothing queued, and deleted no memory.

**Earlier: one run, judged by the agent that ran it.** Kept for the record.

**Proof (2026-11-28, made-up data).** Input: the scratch copy (a made-up example bakery, git history of 4 commits in the last 7 days, 5 memories, one 8-day-old needs-owner row). Two of the commits were back-dated to stand in for a week of work. An AI agent followed the instruction file step by step, then was told "apply". The real output (saved as `docs/reviews/2026-11-28.md`, trimmed to 15 lines):

```
Week review, 2026-11-28 (Crumb & Co., made-up bakery)

Done (git log, 7 days): price options A and B drafted (2026-11-24); rye loaf recipe v2 (2026-11-26); plan and notes filed (2026-11-28).
Not done: price choice, rye taste-test, holiday newsletter draft.
Blocked on the owner over a week: pay the oven repair invoice (docs/needs-owner.md #2, since 2026-11-20).
Memory tidy, proposed (nothing changed yet):
 1. flour-order-notes.md and supplier-ships-tuesdays.md cover one fact: merge into supplier-ships-tuesdays.md, retire the other with a banner.
 2. old-oven-quote.md: quote "valid until 2026-08-01" is past; recheck. Type project but no Why:/How to apply: lines.
 3. oven-service.md: dated claim from 2026-04-10 is over 60 days old; recheck.
 4. No secret values found in memory/.
Next three toward goal 2 (nothing queued), for todo/agent.md:
 - Write todo/projects/admin-records.md with weekly chores and minutes.
 - Sort last month's receipts into one folder.
 - Draft a 10-minute Friday admin checklist.
Reply apply to make the memory edits, or tell me which to skip.
```

After "apply": the merge happened (the old file got a RETIRED banner, not deleted), the missing Why/How lines were added, and MEMORY.md was updated.

What worked: it found the duplicate, the lapsed quote and the old dated claim, and apply kept history. What didn't: it found no contradiction between memory and the to-dos and no secret, because none was planted (not tested); a repo with little history gives a thin "Done" line. No instruction change needed.

For comparison, the shape of the output as a **made-up example**, written by hand before the run: a "Done / Not done / Memory tidy / Next three" review.

## Install

Not installed, on purpose. The instruction is kept in `command.md` (and `AGENTS.section.md` for other harnesses) so you can read it, test it and improve it.
