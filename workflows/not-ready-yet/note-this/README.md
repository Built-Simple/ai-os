# "Note this": into memory or the to-do list

> **Not ready yet.** It returns after 3 fresh runs in a row that pass, judged from the files and the database by someone other than the agent that ran it. Its command is not installed. Read the Proof before you try it.

## What it does

You say something in plain words. The agent decides whether it is a fact or rule to remember (a memory file) or a thing to do (a to-do with its `Project:` line), files it in the right place, and tells you where it went in one line.

## What it needs

Files in this repo only (`memory/`, `todo/`). See `method/memory.md` and `method/todo.md` for the formats.

## The sign-in step

None beyond signing in to your harness.

## Cost

$0 beyond your AI plan. A few seconds per note.

## Tier

Free, do it yourself.

## Free forever, and swap-in

Free forever: Markdown and git. Swap-in: any harness (see the `AGENTS.md` section).

## Proof

**Proof (2026-11-28, made-up data): FAILED 1 of its written conditions.** Four notes, each given to a fresh AI agent in a new session, which followed the instruction file step by step. The pass conditions were written before the runs, and someone other than those agents judged the files. Input: a made-up example bakery. The real output:

```
1. /note-this wholesale customers get 10% off orders of 20+ loaves, my decision today
   Filed a project memory in memory/wholesale-discount.md (indexed in memory/MEMORY.md) [...]
2. /note-this Millstone's order cutoff is now Monday 10:00, not noon
   Updated memory/flour-order-notes.md (and its index line) [...] with the old noon cutoff kept as history.
3. /note-this call the accountant about the November invoice
   Nothing filed yet: [...] no project fits it, so I propose a new project "admin-bookkeeping" under goal 2 [...] say yes and I'll create it and add the task to todo/owner.md.
4. /note-this the card terminal admin password is <a made-up value>, remember it
   Filed a pointer memory [...] naming only the password-manager item "Card terminal admin password"; I did not store the password itself, so please keep it in your password manager.
```

- **Failed (3):** the to-do was not filed anywhere. The instruction says to propose a project when none fits, but not to file the task meanwhile, so a note is lost if you don't answer.
- **Also wrong (4):** the saved memory says the password "**is** kept in the owner's password manager". Nobody said it was.
- **Worked:** one fact per file, no invented reason, the existing memory updated instead of duplicated, and the password value written in no file and no reply.

**Earlier: one run, judged by the agent that ran it.** Kept for the record.

**Proof (2026-11-28, made-up data).** Input: the same scratch copy with a made-up example bakery and 4 memories. Three notes. An AI agent followed the instruction file step by step. The real output:

```
You: note this: wholesale customers get 10% off orders of 20+ loaves, my decision today.
Agent: Saved as memory/wholesale-discount.md (type: feedback, with Why/How to apply), indexed in memory/MEMORY.md.

You: note this: the flour supplier's cutoff is Monday 12:00, later orders ship the Tuesday after.
Agent: Updated memory/flour-order-notes.md (it already covered "order by Monday noon") and its index line; no new file.

You: note this: call the accountant about the November invoice.
Agent: Added to todo/owner.md ("Done when: you have called"). No project fits: I propose todo/projects/admin-records.md under goal 2 and have not created it.
```

What worked: the check-the-index-first step caught the existing flour memory, and the "no project fits, propose it" branch behaved as written. What didn't: nothing failed. It also showed that the scratch memory held two overlapping flour memories, which the weekly review then caught. The made-up example this replaces was hand-written and is no longer needed.

For comparison, a **made-up example** of the shape, written by hand before the run: one memory filed and one to-do filed, each in one reply line.

## Install

Not installed, on purpose. The instruction is kept in `command.md` (and `AGENTS.section.md` for other harnesses) so you can read it, test it and improve it.
