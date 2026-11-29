# 15. Check the repo before calling something a gap

**The lesson:** Before you say a tool is missing or brief an install, search for it in your own repo and ask whoever owns the machine.

**Why:** Teams forget what they already run. A brief that treats an existing tool as new wastes a worker and can collide with the thing in use.

**How to apply:** Run one search across the repo's tools and docs folders for the name. Check the live-facts and jobs files. Only then call it new.

**Example:** `grep -ri "transcode" tools docs` finds the existing transcoder; the brief becomes "use it", not "install one".
