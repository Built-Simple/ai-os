# 1. No "fine" without a fresh look at the real output

**The lesson:** Say a job is fine, running or done only if you looked at its real output in the last hour, and say what you looked at.

**Why:** A status that comes from a plan, a log line that says "ok", or your memory of last time is a guess. Jobs stall silently, and the person relying on your word finds out days later. The failure is trusting a proxy (a dry run, an HTTP 200, a worker's own "done") instead of the thing itself.

**How to apply:** Name the evidence and its time in every status line. "Done" needs the artifact (the file and its size, the merged change, the page returning 200). "Running" needs movement since the last look. Anything older than an hour is "last known <time>: <what>"; look again before repeating it.

**Example:** Bad: "The export is running." Good: "Export: 412 of 600 rows, log tail 03:58 UTC, was 380 at 03:40."
