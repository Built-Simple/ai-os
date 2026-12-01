# templates/

- `CLAUDE.md` - rules for Claude Code and any harness that reads that name.
- `AGENTS.md` - the same rules for harnesses that read `AGENTS.md`.

## One source, many harness files

Keep one rules source (this repo's `CLAUDE.md`, `memory/`, `todo/` and `docs/`). Each harness reads its own instruction
file name: `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and others. Do not write the rules twice. Instead, generate each
enabled harness's file from the one source, as a short pointer plus the shared rules, so no harness has rules the
others lack. A `GEMINI.md` for a harness that reads that name is the same shape as `AGENTS.md`: point at `CLAUDE.md`,
repeat the short version, add a one-line harness note.

Each harness's own terms decide what you may automate on your plan: headless or scheduled runs, plan versus API key,
data use for training, and running work for other people. Read the vendor's current terms before you automate. Only
Claude Code is the reference here; every other harness is preview until it has passed a self-test on your machine:
rules loaded from the generated file, a tool call, a secret used by name without its value in the agent's context or
logs, and a scheduled run. Which instruction file each harness reads is **to be confirmed** against that vendor's docs.

Secrets should never reach any harness: a job or proxy uses the secret by name and the agent sees only the result. The template doesn't include one yet.
