# Free AI operating system guide for Claude Code

Install Claude Code, give it a memory and your passwords safely, and let it set up a team of chats for you. It's free, it's
Markdown in a repo you own, and it isn't made or endorsed by Anthropic.

A free course that your own agent takes you through. It does the work; you do only the steps under **You**; a command proves each
lesson before the next one opens.

**No repo of your own yet?** Do [GETTING-STARTED.md](../GETTING-STARTED.md) first: install Claude Code, run the installer, then come back.

**Start:** open your agent in this folder and say **"continue the guide."** It runs `python3 tools/guide next`. You can stop any
time and say the same thing later.

## How a lesson works

Five parts: **What you'll have**, **You** (your steps, counted), **Your agent** (what it does), **Check** (a command that proves it),
**What broke for us** (a real failure, dated). Your agent runs the check; a lesson is passed only when the check passes, and
`guide/progress.md` is written by the check, not by hand. Each time you go on, the earlier checks run again.

Three things only you can do: say which GitHub account is yours, say which vault is yours, and unlock the vault. The tools ask on
your terminal and stop an agent that has none, but an agent running as you could still open one of its own: only you at your own
terminal makes the yes yours (lessons 2.1 and 3.1 say exactly what is and isn't stopped).

Nothing here has been followed start to finish by someone new yet. Where we haven't proven something, the lesson says so.

## Lessons

They're in the order they open. The number says which part they belong to: 0 start, 1 Claude Code, 2 GitHub, 3 Bitwarden.

| Lesson | | Opens after |
|---|---|---|
| 0.1 | [An AI operating system template for Claude Code: what it is](0.1-what-an-ai-os-is.md) | nothing |
| 0.2 | [What you need for Claude Code, and what it costs per month](0.2-what-you-need.md) | nothing |
| 1.1 | [Install Claude Code and sign in](1.1-install-claude-code.md) | nothing |
| 2.1 | [Claude Code and GitHub: sign in to the right account](2.1-the-right-github-account.md) | 1.1 |
| 2.2 | [Claude Code memory in a private GitHub repo](2.2-your-private-repo.md) | 2.1 |
| 0.3 | [Claude Code setup: let it interview you first](0.3-intake.md) | 1.1, 2.2 |
| 1.2 | [CLAUDE.md best practices: rules that get followed](1.2-rules.md) | 2.2 |
| 1.3 | [Claude Code permissions: a deny list you can test](1.3-deny-rules.md) | 1.2 |
| 1.4 | [Claude Code permission denied: what should happen next](1.4-when-refused.md) | 1.3 |
| 2.3 | [Import ChatGPT memory and chats to Claude Code](2.3-bring-your-memory.md) | 2.2, 1.3 |
| 2.4 | [Claude Code memory: what to save and what goes stale](2.4-memory-and-todos.md) | 1.2 |
| 2.5 | [Before Claude Code builds it: has this been tried already?](2.5-look-before-you-build.md) | 2.4 |
| 3.1 | [Claude Code secrets: connect the right password vault](3.1-the-right-vault.md) | 1.3 |
| 3.2 | [Claude Code secrets management: use a password without reading it](3.2-use-a-key-unread.md) | 3.1 |
| 3.3 | [Leaked API key or password: what to do first](3.3-when-a-key-leaks.md) | 3.1 |

Not written yet: part 4, **Make it stay up** (4.1 remote control, 4.2 after a reboot, 4.3 health check and updates, 4.4 backups).

**Part 5, [your team](your-team.md)**, has no lesson to do: your agent sets it up and shows you every command and its undo. Built and
tested with stand-ins only; not run on a real computer yet.

## Branches

After the trunk. Your intake picks one or two. **None is written yet**; the letters are fixed so your choice keeps.

| | Branch | Needs first |
|---|---|---|
| B | The render pipeline: build, don't generate | the trunk |
| C | Run a channel | the trunk |
| D | Email, calendar and mornings | the trunk |
| E | A website that stays true | the trunk |
| F | Customers | branch D |
| G | Orders and supplies | the trunk |
| H | Files, photos and video | the trunk |
| I | Home | the trunk |
| J | Browsers and accounts | the trunk |
| K | Your own server | the trunk |

## Alongside

[Alternatives to the base three](alternatives.md), the [twenty short lessons](../lessons/README.md), the
[recipes](../recipes/), the [tool library](../tool-library/index.md) (every tool we tried, with the verdict).
