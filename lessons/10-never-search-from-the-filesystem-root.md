# 10. Never search from the filesystem root

**The lesson:** Start every file search in a named folder, never at `/`.

**Why:** A search from the root walks every mounted disk, including slow and network drives. It can run for hours, saturate disk I/O and stall the whole machine, long after the agent that started it has gone.

**How to apply:** Name the folders in the brief and in your commands. If the machine feels slow, look for old search processes started at `/` and stop them before blaming anything else.

**Example:** Do: `grep -r "invoice" ~/work/shop`. Don't: `find / -name "*.csv"`.
