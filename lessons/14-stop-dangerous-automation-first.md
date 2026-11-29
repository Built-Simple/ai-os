# 14. Stop dangerous automation first, then report

**The lesson:** If a user action is about to wake automation you know misbehaves, stop it yourself in the reversible direction first, then tell the owner.

**Why:** A warning the owner must act on, given while they are busy, does not protect anyone. Stopping a service is cheap and reversible; what it would have done may not be.

**How to apply:** Pause the automation (disable the timer, not delete it). Say what you did and how to turn it back on. Verify right after the owner's action. Still ask before anything destructive or outward-facing.

**Example:** The owner is about to add credits to an account a faulty auto-reply job uses. Disable the job, say so, and re-enable only after a test run.
