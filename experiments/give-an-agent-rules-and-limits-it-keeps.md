# Give an agent rules and limits it keeps

Things we tried and what happened. [All groups](README.md)

## Let a small model file tasks into a repository, with a program deciding what it may change

**Partly worked** (2026-11). Tool: Claude Haiku without a screen, a fresh copy of the repository for each run. Cost: not recorded.

It runs on a timer. A program checks that only the few allowed files changed, that there is a result line for each item, and that the document checks pass, and only then merges. In about three and a half days: 8 failure lines in the log, and one time it had to call for help.

Why, or good to know: Items are marked as done only after the merge, so a failed run can be tried again. The count is of failures only: our notes don't say how many runs went well, or how often a task was filed wrongly.

## Test a guard that stops a runaway loop of agent jobs

**Worked** (2026-10). Tool: A script of ours: a stop file, a daily limit on runs and one on dollars. Cost: free.

Seven runs with throwaway settings all did what they should: two were let through, and five refused, for the stop file, the run limit (twice), the dollar limit and missing settings. A refusal is not counted as a run.

Why, or good to know: Know its holes. Deleting its log sets the day's counts back to zero, and it believes the cost the caller gives it: a caller that always says 0 leaves only the run limit. These were tests, not a real runaway.

## Study whether an agent program's hooks can check that work is done, and log every action

**Worked** (2026-10). Tool: Hermes Agent plugins. Cost: not recorded.

Hooks suit the log: a small plugin already fired on every tool result and wrote a line to a file. They do not suit the check, because workers were started by scripts and the program never saw those starts.

Why, or good to know: The moment to check ("the worker says it is done") was not one of the program's events. Nothing was built; this was a study of the installed program.

## Give an agent one command to start a branch and one to open the pull request

**Partly worked** (2026-10). Tool: A script of ours, git. Cost: free.

Two things went wrong. The branch was cut from an old copy of main, even right after a fetch. And adding everything left out a report whose name matched a line in .gitignore: the pull request opened without it.

Why, or good to know: Ask the remote for its newest commit and start from that: done, and it worked in both cases tried. Why the fetch left the old copy was never found. Before finishing, look at what is really staged.

## Give a worker only the tools it needs, and see what happens when one is missing

**Worked** (2026-10). Tool: Claude Code worker, Sonnet, with a list of allowed tools. Cost: not recorded.

Without the Edit tool on its list the worker could not make a one-line fix. It stopped, changed nothing and wrote down the exact line. With Edit added, a second run made the fix, and a second look by another agent agreed.

Why, or good to know: The limit held and cost one extra run. The first check after the edit still failed, because that check reads only what is committed: commit locally, then check.

## Give a command-line agent a short list of what it may run, in place of "skip all permissions"

**Partly worked** (2026-10). Tool: Antigravity CLI (agy). Cost: not recorded.

The list works and the skip flag is gone. The first run ended with exit code 0 and no output: the agent had been refused, because "git -C folder status" is not "git status".

Why, or good to know: Exit code 0 is not proof: a refused tool still gives 0, so the log has to be read. Allowing python3 is a wide grant, not a sandbox.
