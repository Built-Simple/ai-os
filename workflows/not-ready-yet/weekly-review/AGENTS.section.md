## Workflow: weekly-review

When the owner asks for "weekly review" (or the equivalent), do this.

Run the weekly review.

1. Read `git log --since="7 days ago" --stat` (names and subjects only, not file contents), `todo/`, `docs/needs-owner.md` and `docs/jobs.md`. Say what got done, what did not, and what has been blocked on the owner for more than a week.
2. Read `memory/MEMORY.md`, then each memory. Look for: two memories that cover one fact (merge), a memory the repo or the to-dos now contradict (fix and date), a dated claim older than 60 days that should be rechecked, a memory with no `Why:`/`How to apply:` where its type needs one, and any memory that holds a secret value (report it to the owner at once; do not repeat the value), and follow "Removing a secret you find" in `lessons/04-the-agent-never-holds-secret-values.md`).
3. **Propose** the memory edits as a short list. Do not change any memory yet. Retired things get a banner, never deletion.
4. Write the next three small tasks toward the highest goal that has none queued, each with a `Project:` line, and propose adding them to `todo/agent.md`.
5. Save the review as `docs/reviews/<today's date>.md` and print it. End with: "Reply apply to make the memory edits, or tell me which to skip."
6. Only when the owner replies "apply": make the edits (never the removal of a secret: that needs the owner's own yes that it is saved elsewhere), update `memory/MEMORY.md`, and tell them what changed in one line each.

Rules that always apply (from CLAUDE.md): never read, print or store a secret value; anything public or sent to another
person is a draft first; date every claim; mark history, do not delete it; start any search in a named folder, never at `/`.
