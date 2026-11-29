# 7. One task per worker

**The lesson:** Give each worker one bounded task with a clear "done", then retire it.

**Why:** A worker carrying several tasks accumulates context, drifts, and cannot be judged: nobody can say whether it finished. Long-lived helpers also carry stale assumptions into new work.

**How to apply:** Write a brief with the goal, what is ruled out, the files to read, the scope, and the evidence of done. Check the result yourself before you report it. Keep a separate, long-lived owner for each project's direction and make workers disposable.

**Example:** Brief: "Fix the broken link on /pricing. Done when the page returns 200 and the link goes to /signup. Touch nothing else."
