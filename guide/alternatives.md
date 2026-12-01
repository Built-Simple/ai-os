# Alternatives to the base three

Every tool here can be swapped. "Free forever" means open source or self-hosted, so it cannot be taken away or
repriced. "Swap-in" means a different product that does the same job. Effort is an estimate for one capable agent:
**h** = hours, **d** = days. Check each tool's current price and licence before you rely on it.

## GitHub (the repo)

The repo is plain files and git history, so nothing is trapped.

| | Alternative | Swap effort |
|---|---|---|
| Free forever | A bare git repo on your own machine or server, or a self-hosted forge such as Gitea or Forgejo | h |
| Swap-in | GitLab or Bitbucket | h |

What you change: the remote URL. If you use the `gh` tool in scripts, those calls change too.

## The harness (the CLI agent)

Your rules and memory are Markdown files. They move with you.

| | Alternative | Swap effort |
|---|---|---|
| Free forever | An open-source agent such as opencode or Goose, on a local model | h to install; d to retest your prompts |
| Swap-in | OpenAI Codex CLI or Gemini CLI, on your own plan or key | h to d |

What you change: the instruction file name (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`). The template shows how to keep them as one source; you or your agent write each file. Claude Code is the reference. Other harnesses are previews until run on a real machine. Check
each one's terms of use before unattended use.

## The machine

| | Alternative | Swap effort |
|---|---|---|
| Free forever | A spare computer you already own, running Linux | h |
| Swap-in | A small cloud server from any provider, or a mini PC you buy | h |

What you change: nothing in the repo. Clone it onto the new machine, sign the harness in again, and re-add your
secrets through the secrets path.
