# 8. Hand-offs need ids

**The lesson:** Every hand-off between agents gets an id, an owner and a status, and the id goes in the message.

**Why:** A request sent by message alone has no owner and no end. It is acknowledged by nobody, and when it stalls nobody can tell, so work falls between agents silently.

**How to apply:** Open a ledger entry before you ask (from, to, ask, source, due). The receiver acks it and closes it with a result. A check lists open ones that are unacked, blocked or past due. Put the id in the message.

**Example:** `python3 recipes/git-as-bus/handoff/handoff.py open --from planner --to builder --ask "draft the FAQ" --due 120` prints `H-20270301-004`; send "H-20270301-004: please draft the FAQ."
