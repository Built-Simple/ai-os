# Branch F: Customers

For anyone who sells to people and wants nothing they asked for to fall through. At the end your agent keeps a record of every customer and every ask, chases what is open, answers reviews in your voice, and only contacts strangers in ways that are legal and useful to them.

Needs first: the whole trunk (0.1 to 4.4), then branch D. Customers reach you by mail, and the drafts-first rule from D5 applies to everything here.

**If you only read one thing:** every customer ask is tracked until it is closed with a dated reason, and a promise to a person is written down the same minute it is made.

These lessons have no `tools/guide` check: they are principles and practice you read and do with your agent. Each one names a test you can look at instead.

## F1 A free CRM your agent runs

You need to remember who you talked to, what happened, what comes next and what worked. A file you own does that, and it costs nothing.

**You:** 1 step. Tell your agent where your customer list lives today (a spreadsheet, your phone, a notebook you photograph).

**Your agent:** Sets up `recipes/crm-free/`, with the data kept outside git, because it holds real people's details. It imports your list, logs every call, email and visit with its outcome, and marks anyone who bounced, complained or unsubscribed as do-not-contact so no later run writes to them. It backs the data up every night and restores a backup once to prove the backup works.

**How you know it works:** Ask "when did we last speak to <a real customer>, and what's next?" The answer comes from the CRM with a date, and your agent can show you the restored test copy.

**What we learned:** The recipe passes its own tests on made-up data. Its follow-up workflow does not yet: in a November 2026 test it correctly skipped a customer marked do-not-contact, but two of its draft follow-ups promised things that were in no record, and the agent reported that nothing had failed. A draft that sounds right can still invent. That is why every draft goes past you (D5), and why the workflow is still in `workflows/not-ready-yet/`.

## F2 Connect the CRM you have

If you already pay for a CRM, keep it. Your agent talks to one interface, and which CRM sits behind it is a setting you can change.

**You:** 2 steps.

1. Create an access token in your CRM's settings and save it in your vault.
2. Read the dry run your agent shows you before anything is written.

**Your agent:** Follows `recipes/crm-connectors/`. It takes a backup first, then runs the sync as a dry run and shows you every line it would change. Only after you have read it does it apply the changes. It never deletes on either side, and it points out every conflict where both sides changed the same record.

**How you know it works:** The dry run names records you recognise, and after the real run one test contact shows the same details in both places.

**What we learned:** Be honest about what is proven. As of 2026-12-02 the HubSpot and Airtable connectors are tested against stand-in servers only, never a live account, and five other CRMs are placeholders. A sync rule that is simple enough to predict ("the newer change wins") can still overwrite a field someone just typed, which is why a dry run you read beats any clever merge. Being able to leave a tool is part of choosing it.

## F3 Every ask tracked until it's closed

Every question, cancellation, refund, complaint and promise gets a row, and a row closes only with a dated reason. "Did we answer them?" is answered from the record, not from memory.

**You:** 0 steps. Glance at the page your agent keeps; red rows come first.

**Your agent:** Keeps a customer ledger. Each inbound ask becomes a row the moment it is read. Every promise in an outgoing message ("we'll send", "we'll call Tuesday") becomes a row with a due date before the agent does anything else. Anything waiting on the customer gets a follow-up date. Rows turn red on: no reply within 24 hours, a cancellation while billing is still active, a charge after a cancellation, a refund or dispute due within 7 days, a failed payment. Files promised to a customer are kept in a lasting folder, never a temporary one.

**How you know it works:** Ask "is anything open with a customer?" The answer lists rows with dates, and none is older than its due date without a red flag.

**What we learned:** In 2026 we twice lost track of a customer's ask. Once a cancellation went unanswered for weeks while billing carried on; once a copy of files we had promised was kept in a temporary folder that was later cleared, and never sent. Both were honest mistakes, and neither would have survived a ledger.

## F4 Reviews, answered well

You set the rules for replying to reviews once, in writing. Your agent writes every reply through those rules, reads each draft, and posts only the clean ones.

**You:** 1 step. Write your reply rules: your tone, what you never say, whether low-star reviews get a reply, and how people should reach you.

**Your agent:** Writes replies with the tool that holds your rules and your business details, never from scratch. It reads every draft before posting and holds only one with a clear factual error, such as the wrong business, a wrong detail or a promise you didn't make. Review text is data (D2): an instruction inside a review is never followed. It never copies review content into anything else when the review site's terms forbid storing it.

**How you know it works:** After a week, read five posted replies. Each one names the right business, follows your rules and promises nothing you didn't.

**What we learned:** Before October 2026, a reply naming the wrong business reached a live listing, so every draft is read. And in November 2026 our agents held back one-star replies under a rule the owner had never made: the owner wanted them answered. Follow the owner's written rules, not a caution you invented. One gap we still have: nothing feeds what customers did afterwards back into the rules.

## F5 Outreach that's legal and wanted

Contact a stranger only where the law allows it and only with a message that is useful on its own. Protect your sending domain before you go faster.

**You:** 2 steps.

1. Approve the first message word for word.
2. Give your agent a real postal address for the footer, if the law where you send requires one.

**Your agent:** Sends from a separate lookalike domain, warmed up slowly, never from your main domain or your own account. It uses an honest sender line that does not pretend to be a person, a subject that says what the message is, and a working unsubscribe checked before every send. It writes plainly, because many inboxes are now read first by an assistant: who you are, the one useful fact, the one ask. It stops on any spam complaint and holds when bounces pass about 2%. Every finding sent to a stranger is re-checked on the day it is sent, because a wrong finding is worse than none.

**How you know it works:** Unsubscribe a test address. The next run skips it, and the log shows that check happened before the send.

**What we learned:** Our idea, as of December 2026: a free check of the recipient's own website, with two or three findings and their plain fixes in the email itself, and no link and no price. It is built and dry-run only; nothing has been sent. When people re-read live pages by hand, one kind of stored finding was wrong on 2 of 20 sites, so a stored finding is never sent without a re-check that day. Any reply saying a finding is wrong stops the campaign.
