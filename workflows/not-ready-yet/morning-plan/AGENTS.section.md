## Workflow: morning-plan

When the owner asks for "morning plan" (or the equivalent), do this.

Make today's plan for the owner. Do not start any task; the owner says "go".

1. Read `todo/goals.md`, `todo/owner.md`, `todo/agent.md`, the project files they point to, `docs/needs-owner.md`,
   `docs/jobs.md` and `docs/live-facts.md`. Read the originals, not summaries.
2. Write a plan of at most 25 lines with these parts:
   - **Top three for the owner**: the three most useful things only the owner can do, each as ONE line with the exact next step.
   - **The agent will take today**: up to three small tasks from `todo/agent.md`, each with its `Project:` line. If the list has fewer than three, fill the rest with small tasks toward the highest goal that has none queued, and say they are new.
   - **Waiting on others**: items blocked on someone else, with the date last checked (or, if the files give none, the date it was blocked, and say so).
   - **Stale**: any `docs/live-facts.md` row whose date is older than 30 days.
   - **Follow-ups due**: if `recipes/crm-free/crm.py` is set up (a CRM_HOME exists), run `python3 recipes/crm-free/crm.py --json list-due` and report the count only. Skip this line if there is no CRM.
3. Save it as `docs/morning/<today's date>.md` (create the folder if needed) and print it.
4. End with: "Say go to start the agent's tasks."

Rules that always apply (from CLAUDE.md): never read, print or store a secret value; anything public or sent to another
person is a draft first; date every claim; mark history, do not delete it; start any search in a named folder, never at `/`.
