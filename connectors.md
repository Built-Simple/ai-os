# Connectors

Pointers only. We do not copy or redistribute third-party code. Use each vendor's own install page; check it for the
current command, because commands change.

**Read-only first.** Give a connector the narrowest access that does the job and widen it only on the owner's word.
A connector that needs a login on an app you don't control is a connector the agent can't use unattended.

| What | Where to get it | Notes |
|---|---|---|
| Claude Code (the reference harness) | Anthropic's Claude Code docs, "Setup" page | Runs on your own plan or API key |
| Claude Agent SDK | Anthropic's Agent SDK docs | For building your own runners |
| Other agent CLIs | Each vendor's own docs (OpenAI Codex CLI, Google Gemini CLI, others) | Preview here; which instruction file each reads is to be confirmed |
| git and GitHub CLI | git-scm.com and cli.github.com, "Installation" pages | Your repo is your memory |
| rclone | rclone.org "Install" page | One-way backup to a drive |
| Bitwarden CLI / Secrets Manager, or Vaultwarden | Bitwarden's docs; the Vaultwarden project's wiki | Secrets by name; whether self-hosted Vaultwarden offers Secrets Manager is to be confirmed |
| age | The age project's README, "Installation" | File encryption |
| Python, systemd, tmux, nftables | Your distribution's package manager | Timers, sessions, firewall |
| GitHub, Stripe, Cloudflare, Notion, Linear, Atlassian, Slack, Figma, Sentry, Playwright connectors | Each vendor's own MCP or integration docs page | Check each vendor's terms for automated use |
| Google Workspace (mail, calendar, drive) | Google's developer documentation | Needs an API route, not a browser login |
| Community plugin marketplaces | The marketplace's own page | Opt-in only; review before you install |

## Rules

- Install commands live on the vendor's page. If you add one here, add the link, not a copy of the page.
- Never put a token in this file. Name the vault item.
- Mark a connector you have not run yourself as untested.
