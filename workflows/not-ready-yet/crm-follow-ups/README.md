# Follow-ups from the free CRM

> **Not ready yet.** It returns after 3 fresh runs in a row that pass, judged from the files and the database by someone other than the agent that ran it. Its command is not installed. Read the Proof before you try it.

## What it does

Lists the CRM tasks that are due, looks at what you last said to each person, and writes a draft follow-up for each one. It sends nothing. When you say a draft went out, it logs the activity and ticks the task.

## What it needs

The free CRM recipe (`recipes/crm-free/`, Python standard library only; follow its "Setup in 5 minutes"). To actually send, your own mail (the `recipes/agent-email/` mailbox or your normal mail app, by you).

## The sign-in step

None for the CRM (it is a local file). Sending mail is yours: the agent only writes drafts.

## Cost

$0. The CRM has no account and no subscription.

## Tier

Free, do it yourself (the CRM recipe also lists do-with-us and do-for-you tiers).

## Free forever, and swap-in

Free forever: `crm.py` with a SQLite file or CSV sheets. Swap-in: a paid CRM through `recipes/crm-connectors/` (HubSpot, Airtable); the workflow text does not change.

## Proof

**Proof (re-run 2026-11-28, made-up data): the tool steps passed, one drafting rule was BROKEN.** An AI agent followed the corrected instruction file step by step; then a second agent, in a new session with no memory of the first, was told "sent 1". Neither had seen the first run. The result was checked in the CRM database and the saved files, not from their reports. Input: a made-up example bakery's free CRM with 3 contacts, 2 calls/emails and 4 tasks (3 due, one for a contact tagged `do_not_contact`). The real output (the saved index and the second session's reply, shortened):

```
# Follow-up index 2026-11-28
1. Rosa Alvarez - task e53271eea14b "Follow up on bread samples" (due 2026-11-27) - drafts/follow-ups/2026-11-28-rosa-alvarez.md
2. Dev Patel - task b9924470c909 "Send wedding cake quote" (due 2026-11-28) - drafts/follow-ups/2026-11-28-dev-patel.md
Skipped: Sam Quit - task 245a726ee5bc "Check in" - tagged do_not_contact.

New session. You: sent 1
1. Rosa Alvarez: logged the email "Your thoughts on the wholesale bread samples?" as sent (2026-11-28) and marked task e53271eea14b done.
```

- **Worked:** session 1 changed nothing in the CRM. Session 2 added exactly one activity and ticked exactly one task, both the right ones. The do-not-contact person got no draft.
- **Broken:** "use only what is in the CRM". One draft says "the wedding cake quote I promised" and the other offers "a simple weekly order". Neither is in the CRM. The agent reported that nothing failed. **Read every draft before you send it.**
- **Unclear:** the index does not hold the subject, so session 2 took it from the draft.
- **What the first run broke (same day):** the old text did not say how to check a tag, and "sent 1" meant nothing in a new session.

## Install

Not installed, on purpose. The instruction is kept in `command.md` (and `AGENTS.section.md` for other harnesses) so you can read it, test it and improve it.
