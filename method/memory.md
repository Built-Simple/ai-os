# Memory format

Memory is a folder of small Markdown files the agent reads at the start of work. It exists so a fresh session does not
have to be re-taught what the owner already told an earlier one.

## The rules

1. **One fact per file.** A memory is one rule, one preference or one pointer. If you need "and", split it.
2. **Frontmatter** at the top of every file:

   ```markdown
   ---
   name: short-kebab-case-slug
   description: one line used to decide whether this is relevant
   metadata:
     type: user | feedback | project | reference
   ---
   ```

3. **Types.**
   - `user`: who the owner is, their role and preferences.
   - `feedback`: how the owner wants you to work, with the reason. Corrections and confirmed approaches both count.
   - `project`: ongoing work, goals and constraints that the code or history cannot tell you.
   - `reference`: where something lives outside the repo (a dashboard, a ticket queue, a doc).
4. **Body.** State the fact. For `feedback` and `project`, add a **Why:** line (what happened or what the owner said)
   and a **How to apply:** line (when this rule fires).
5. **Index.** `memory/MEMORY.md` has one line per memory: `- [Title](file.md) - one-line hook`. No frontmatter, and
   never the memory's content. It is what the agent reads first.
6. **Link with `[[name]]`.** Refer to another memory by its `name:` slug. A link to a memory that doesn't exist yet
   marks something worth writing later.
7. **Update, don't duplicate.** Before saving, check whether a memory already covers it, and edit that one. Delete a
   memory that turns out to be wrong.
8. **Don't save what the repo already records:** code structure, past fixes, git history, the rules file. If asked to
   remember one of those, save what was non-obvious about it.
9. **Date it.** A fact that can drift carries its date. A recalled memory is a claim about the past; check a named file,
   flag or path still exists before acting on it.
10. **No secrets, no private personal data.** Write where one is kept only if the owner told you. Found one in a memory? Follow "Removing a secret you find" in `lessons/04-the-agent-never-holds-secret-values.md`: it may be the only copy.

## Worked examples

See `memory/` for three made-up examples (one `feedback`, one `project`, one `reference`) and the index.
