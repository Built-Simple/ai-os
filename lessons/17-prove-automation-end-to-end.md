# 17. Prove automation's first real run end to end

**The lesson:** After you install automation, show its first real run reach its real destination; an exit code is not proof.

**Why:** Syntax checks and a 200 from an API only prove the call was accepted. The trigger can fire into nothing, and the automation looks healthy while nothing arrives.

**How to apply:** Run it once for real and look at the destination: the message received, the file written, the post visible. Keep a canary that exercises the whole path on a schedule.

**Example:** A new wake script returns 200 for a day. The first real check shows no session started. Fix the wake, then confirm one actually arrives.
