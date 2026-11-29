# 9. Cheap checks before model calls

**The lesson:** Check status with a plain script on a timer, and wake an agent only on a real hit.

**Why:** Polling with a model costs a full session per look, and most looks find nothing. The same signal costs almost nothing from a script. Over time the waste exceeds the work.

**How to apply:** Write the check as a script. Run it on a timer. Wake an agent once per distinct problem (a key), not once per check. Raise an alarm after three failures in a row, and send one "alive" line a day so silence means broken, not fine.

**Example:** A timer runs `check_orders.py` every 15 minutes. It prints nothing when the queue is empty and exits 1 with one line when an order is stuck; only that wakes an agent.
