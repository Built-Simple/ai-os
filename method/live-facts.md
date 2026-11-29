# Live facts

Docs and memory copy facts, and copies drift. `docs/live-facts.md` is the one place to fix a fact that goes stale:
where something deploys from, which account a task uses, which address a service answers on.

## The rules

- **One row per fact that goes stale.** Not every fact. Only the ones that change or that a mistake about would hurt.
- **Every row has a read-only check.** A command or page anyone can run to see whether the row is still true, with no
  side effects.
- **Before relying on a row, run its check.** If it disagrees with the row, the row is wrong. Fix it.
- **When you change the thing, change the row and its date in the same change.**
- **An owner for each row**, so someone is responsible for noticing when it drifts.
- **Mark what you couldn't check.** A row you could not verify says *unverified* with the date you tried.
- Docs link to the row instead of repeating the fact.

## Row format

| Thing | Current fact | How to verify (read-only) | Owner | Last verified |
|---|---|---|---|---|

Template: `docs/live-facts.md`.
