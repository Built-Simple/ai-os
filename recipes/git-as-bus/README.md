# Recipe: git as the bus

**What it is.** One git repo is every agent's shared memory *and* its message bus. Rules, facts, to-dos, messages,
reports and hand-offs are all plain files. An agent starts a session by reading the repo and ends it by writing back.
Nothing depends on one vendor's chat history, so you can swap or mix models and harnesses freely.

| | |
|---|---|
| **Time** | 30-45 min to lay out the folders; minutes per agent after that |
| **Money** | $0 (a free private repo on any git host) |
| **Hardware** | None. Any machine that can run `git` and Python 3 |
| **Tier** | **Free** (you follow this README). Do-with-us: we set up the checks and the auto-merge. Do-for-you: we run it |

## Why git

Any model, in any harness (CLI agent, IDE agent, chat tool with a git connector), can read and write text files. Git
adds what a chat window lacks: history you can audit, branches for risky changes, review before merge, free hosting,
and a copy on every machine. Few restrictions apply: no vendor account to share, no API to wait for. A pasted file or a
`git push` is the whole protocol. Big files do not belong here; see `recipes/drive-for-big-files/`.

## Conventions

Lay these out at the repo root. Names are suggestions; keep them stable so agents can rely on them.

| Path | Purpose |
|---|---|
| `CLAUDE.md` / `AGENTS.md` | Rules every agent reads first: who you work for, hard lines, where things live. Generate the per-harness copies from one source |
| `memory/` | One fact per file (`name`, `description`, `type`) plus a one-line-per-entry `MEMORY.md` index. Preferences, corrections, decisions |
| `todo/` | `goals.md` -> `projects/` -> sub-projects -> tasks. A task's second line is `Project: <file>` so nothing floats free |
| `agents/<name>/inbox/`, `outbox/` | Messages as small dated Markdown files (`2026-11-23-0915-<slug>.md`). The sender writes into the *recipient's* `inbox/`; the recipient moves it to its own `outbox/` or archive when answered. Never edit someone else's outbox |
| `reports/` | Finished-work reports: what was done, the evidence (PR, file, URL), what is next |
| `handoffs/ledger.jsonl` | The hand-off ledger (tool below): every ask between agents gets an id and `open -> ack -> block/done` |
| `jobs/jobs.jsonl` | Registry of long jobs: id, owner, started, due, how to check it. A timer script reads it and flags stalled or overdue work |
| `docs/live-facts.md` | Facts that drift (what is deployed where, which account to use), each with an owner and a date |

**Never delete history; mark it.** When something stops existing, add a banner at the top of its doc
(`> NOT CURRENTLY DEPLOYED (2026-11-23). <what happened>`) instead of removing it. Date claims that can drift
("confirmed 2026-11-23"). Git already keeps the past; the banner tells the *next agent* it is the past.

## Hand-off tool

`handoff/handoff.py` (stdlib only, ~200 lines) keeps the ledger. Events are appended, state is computed.

```bash
H=recipes/git-as-bus/handoff/handoff.py        # copy it to tools/handoff/ in your repo
python3 $H open --from lead --to builder --ask "add the signup page" --source todo/projects/site.md --due 240
python3 $H ack   H-20270301-001-a3f --by builder
python3 $H block H-20270301-001-a3f --on "owner must approve the domain"
python3 $H done  H-20270301-001-a3f --by builder --result "PR #12 merged"
python3 $H list --open --to builder      # a recipient's queue
python3 $H summary                       # total, open, unacked, acked, blocked, stale, done
python3 $H verify                        # exits 1 on duplicate ids or events for unknown ids
```

Put the id in any message that mentions the work, so the thread and the ledger can be joined. Add this line to
`.gitattributes` so two agents appending on different branches merge cleanly instead of conflicting:

```
handoffs/ledger.jsonl merge=union
```

Run `verify` in CI (or a timer) after merges. Ids carry a random suffix so two clones that both open "001" never
collide. Tests: `tools/run-tests`.

## Working rules for agents

1. **Never edit an auto-synced checkout.** If a sync job (a timer, a Drive/Dropbox mirror, an IDE auto-commit) keeps one
   clone fast-forwarding and committing, that clone is the *sync's*. Edits there race the sync and produce conflicts or
   lost work. Do real work in a worktree or fresh clone:
   `git worktree add ../work-<task> -b <task> origin/main`, then `git worktree remove` when merged.
2. **Change by pull request.** Branch, commit, push, open a PR. Commits say *why* in the body.
3. **Self-merge on passing checks.** If tests and scans pass and the change does not widen what an agent may do
   (permissions, spending, outbound messages, secrets handling), the author squash-merges it. Changes that *do* widen
   authority wait for the owner. Rebase before pushing when another agent works in the same repo, and touch only your own
   folder where you can.
4. **No secrets in git, ever.** Write the name of the vault entry, never the value. Add a secret scan to CI.
5. **Read the source, not a summary.** Open the original message or file before acting on a hand-off.

## Steps for your agent

1. Create a private repo and clone it. Give it the layout above (the template's `templates/` and `todo/` folders start it).
2. Copy `handoff/` to `tools/handoff/`; add the `.gitattributes` line; run its tests.
3. Add CI: the handoff tests, `handoff.py verify`, and a secret scan. Allow squash merge; require checks to pass.
4. Tell each agent, in `CLAUDE.md`: read `CLAUDE.md`, `memory/MEMORY.md`, then your `inbox/` and `handoff list --to <me>`; work in a worktree; answer by PR.
5. If a sync job mirrors the repo somewhere, write its checkout path in `docs/live-facts.md` as "do not edit".

## Verification

- `tools/run-tests` passes (10 tests).
- Open a hand-off from agent A to agent B on two different branches, merge both: `handoff.py verify` prints `ok` and `list` shows both.
- A fresh agent in a new session can state your hard lines and the next task using only the repo.
- `git status` in the synced checkout stays clean while agents work.

## Failure modes

- **Merge conflict in the ledger.** Missing `merge=union`. Keep both sides' lines; run `verify`.
- **Two agents edit one file.** Give each its own `inbox/`, `outbox/` and report folder; shared files (`live-facts.md`, to-do lists) change by small PRs.
- **Stale facts.** An undated claim is trusted forever. Date it, give it an owner, re-check on a timer.
- **Hand-offs rot.** Nothing wakes the recipient. Add a timer that runs `list --open` and flags `STALE` or `OVERDUE`.
- **Repo bloat.** Media and archives in git cannot be removed cleanly. Keep them out (size rules in the Drive recipe).
- **A harness that cannot push.** It writes its report into `inbox/` text; a push-capable agent commits it.
