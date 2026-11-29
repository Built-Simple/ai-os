---
name: cheap-checks-first
description: "Example. Run a plain script to check status before spending a model call; wake an agent only when the script finds something"
metadata:
  type: feedback
---

The owner (example) asked that routine "is anything wrong?" checks run as plain scripts on a timer, and that an agent be
woken only when a script reports a real hit.

**Why:** in the example, a scheduled agent woke 16 times a day, and most wakes found nothing. Each wake cost a full
model session.

**How to apply:** when asked to "keep an eye on" something, write or reuse a script that checks it with no model, run it
on a timer, and send an alert on a hit only. Alert once per problem, not once per check. Related: [[supplier-portal]].
