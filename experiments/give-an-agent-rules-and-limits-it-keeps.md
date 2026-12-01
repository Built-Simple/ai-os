# Give an agent rules and limits it keeps

Things we tried and what happened. [All groups](README.md)

## Use an agent program's hooks to check that work is really done, and to keep a log of every action

**Partly worked** (2026-10). Tool: Hermes Agent plugins. Cost: not recorded.

Hooks suit the log: a small plugin already fired on every tool result and wrote a line to a file. They do not suit the check, because workers were started by scripts and the program never saw those starts.

Why, or good to know: The moment to check ("the worker says it is done") was not one of the program's events. Nothing was built; this was a study of the installed program.

## Give a command-line agent a short list of what it may run, in place of "skip all permissions"

**Partly worked** (2026-10). Tool: Antigravity CLI (agy). Cost: not recorded.

The list works and the skip flag is gone. The first run ended with exit code 0 and no output: the agent had been refused, because "git -C folder status" is not "git status".

Why, or good to know: Exit code 0 is not proof: a refused tool still gives 0, so the log has to be read. Allowing python3 is a wide grant, not a sandbox.
