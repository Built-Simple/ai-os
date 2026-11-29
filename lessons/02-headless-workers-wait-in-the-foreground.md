# 2. Headless workers wait in the foreground

**The lesson:** A headless run ends when its last turn ends, so do the work in the foreground and wait until the deliverable exists.

**Why:** In the setup we run, background tasks started by a non-interactive run were killed shortly after the run's last turn, so the worker reported success and the work it launched never finished. Harnesses differ, so test yours. Either way the failure is the same: treating "started" as "done".

**How to apply:** Run each command in the foreground with a timeout you chose. Put long jobs on a timer or a service that outlives the run. Tell the worker, in its brief, not to finish until the artifact exists or it has a written blocker.

**Example:** Brief: "Run the build in the foreground and wait. Do not finish until dist/ exists or you have written down why not."
