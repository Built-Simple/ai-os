# The to-do tree

Work is organised as **goal -> project -> sub-project -> task**.

| Level | What it is | Where it lives |
|---|---|---|
| Goal | A long-term outcome the owner cares about, in priority order | `todo/goals.md` |
| Project | A body of work that serves one goal | `todo/projects/<name>.md` |
| Sub-project | A chunk of a project big enough to have its own plan | a heading inside the project file |
| Task | One run's worth of work, with a clear "done" | a list in `todo/<owner>.md` |

## Rules

- **Every project sits under a goal.** A project with no goal is either dropped or a goal is missing.
- **A task takes a `Project:` line as its second line**, naming the project file. A project file's first lines carry a
  `Goal:` line naming the goal. This is what lets an agent that finds an empty list pick the next task toward the top
  goal.
- **One run, one task.** A task fits one session and has a stated "done" (a file, a merged change, a page returning 200).
  If it doesn't fit, it is a project; break it down.
- **One list per owner.** Each human or agent role has its own list. A task goes on the list of whoever does it.
- **Only small tasks go on the lists.** Big work gets a project file with the breakdown; tasks link back to it.
- **Tick off with evidence.** A task is done when the artifact exists, not when someone says so.
- **When lists run dry,** an agent writes the next three small tasks toward the highest goal that has none queued.

## A task item

```markdown
- [ ] Draft the spring newsletter (est. 30 min)
  Project: todo/projects/launch-checklist.md
  Done when: draft saved at drafts/newsletter-spring.md and listed in docs/needs-owner.md for review.
```

A skeleton is in `todo/`.
