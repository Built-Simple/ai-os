---
description: File a note into memory or the to-do list
argument-hint: [what to note, in your own words]
---

File this note: $ARGUMENTS

1. Decide what it is.
   - A **fact, rule or preference to remember** (how the owner wants things done, where something lives, a decision and its reason) -> a memory.
   - A **thing to do** -> a to-do.
   - Both -> do both, linked.
2. **Memory:** follow `method/memory.md`. One fact per file in `memory/`, with the frontmatter, a **Why:** and **How to apply:** line for feedback and project types, dated if it can drift. First check `memory/MEMORY.md` for a memory that already covers it and update that one instead. Add or update its one-line index entry. Never save a secret value: if the note contains one, file nothing from it and tell the owner you did not save it, that they need to save it themselves, and that it should be changed because it is now in this chat. Never write where it is kept unless the owner told you.
3. **To-do:** follow `method/todo.md`. Put it on the list of whoever will do it (`todo/owner.md` or `todo/agent.md`) as a small task with a stated "done when" and a `Project:` line second. Every project sits under a goal in `todo/goals.md`. If no project fits, say so and propose one under the closest goal; create it only if the owner agrees or the fit is obvious. If it is too big for one session, make it a project and list its first small task.
4. Reply in ONE line: what you filed and where. Do not commit or push unless asked.

Rules that always apply (from CLAUDE.md): never read, print or store a secret value; anything public or sent to another
person is a draft first; date every claim; mark history, do not delete it; start any search in a named folder, never at `/`.
