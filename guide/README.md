# Your AI Business: a free guide for Claude Code

Install Claude Code, give it a memory and your passwords safely, and let it set up a team of chats for you. It's free, it's
Markdown in a repo you own, and it isn't made or endorsed by Anthropic.

A free course that your own agent takes you through. It does the work; you do only the steps under **You**; a command proves each
lesson before the next one opens.

**The order:** 1) install Claude Code ([1.1](1.1-install-claude-code.md)); 2) run the installer from
[GETTING-STARTED.md](../GETTING-STARTED.md), which makes your own private repo in `~/my-ai-os`; 3) in a terminal, `cd ~/my-ai-os`,
run `claude`, and say **"continue the guide."** Your agent runs `python3 tools/guide next` there. It works only inside your repo
folder (`~/my-ai-os`), not in a copy of this public template. You can stop any time and say the same thing later.

## How a lesson works

Trunk lessons (parts 0 to 4) have five parts: **What you'll have**, **You** (your steps, counted), **Your agent** (what it
does), **Check** (a command that proves it), **What broke for us** (a real failure, dated). Your agent runs the check; a lesson
is passed only when the check passes, and `guide/progress.md` is written by the check, not by hand. Each time you go on, the
earlier checks run again.

Four things only you can do: say which GitHub account is yours, say which vault is yours, unlock the vault, and restart the
computer for 4.2. The tools ask on your terminal and stop an agent that has none, but an agent running as you could still open
one of its own: only you at your own terminal makes the yes yours (lessons 2.1 and 3.1 say exactly what is and isn't stopped).

Nothing here has been followed start to finish by someone new yet. Where we haven't proven something, the lesson says so.

## Lessons

They're in the order they open. The number says which part they belong to: 0 start, 1 Claude Code, 2 GitHub, 3 Bitwarden, 4 make it stay up.

| Lesson | | Opens after |
|---|---|---|
| 0.1 | [Your AI Business with Claude Code: what it is](0.1-what-your-ai-business-is.md) | nothing |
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
| 4.1 | [Claude Code remote control: run it from your phone](4.1-remote-control.md) | 1.2, 2.4 |
| 4.2 | [Claude Code after a reboot: what comes back by itself and what needs you](4.2-after-a-reboot.md) | 4.1 |
| 4.3 | [Claude Code health check, updates and a one-step undo](4.3-health-check-and-updates.md) | 2.2, 4.1 |
| 4.4 | [Backups for Claude Code: prove one restores](4.4-backups-that-restore.md) | 2.2, 4.3 |

Part 4, **make it stay up**, is new (December 2026) and nobody has done its real restart (4.2) through these pages yet. Only you can
prove 4.2, by restarting the computer, so like 3.2 a recorded 4.2 pass is trusted from then on. 4.1 looks for a running session only
when you run `guide check 4.1`; closing that window later doesn't take Part 4 off. The checks are tested on
Linux, with stand-ins; on a Mac they are written for it but haven't run on one. In WSL on Windows they run just as on Linux, and
closing every Ubuntu window stops WSL and your remote control session with it.

**Your first build, [a live map of your AI business](first-build-your-map.md)** (after 2.2): your agent builds it on your computer
from [a spec](first-build-map-spec.md), and it grows as you add agents, tools and jobs. No check to pass; a reference answer is in
`answers/first-build-map/`, tested in Chromium on Linux, not yet by someone new.

**Part 5, [your team](your-team.md)**, has no lesson to do: your agent sets it up and shows you every command and its undo. Built and
tested with stand-ins only; not run on a real computer yet.

## Branches

After the whole trunk (0.1 to 4.4). Your intake picks one or two; `python3 tools/guide next` names their files once 4.4 has passed.

Branch lessons are different from the trunk: they are **principles and practice, read and done with your agent, not gated by a
check**. Each is a short section: the principle in a sentence or two, your steps (counted), what your agent does, one thing you can
look at to know it works, and what we learned, dated. They tell what went wrong for us in general words, not as bug reports. Where
something is untested or was tried only once, the lesson says so.

| | Branch | Needs first (every branch: the whole trunk, 0.1 to 4.4) | Relies most on |
|---|---|---|---|
| B | [The render pipeline: build, don't generate](branch-b-render-pipeline.md) | part 5, and an NVIDIA card | part 4 |
| C | [Run a channel](branch-c-run-a-channel.md) | part 5 | parts 2 and 4 |
| D | [Email, calendar and mornings](branch-d-email-calendar-mornings.md) | nothing more | part 3 |
| E | [A website that stays true](branch-e-website-that-stays-true.md) | nothing more | parts 2 and 3 |
| F | [Customers](branch-f-customers.md) | branch D | branch D |
| G | [Orders and supplies](branch-g-orders-and-supplies.md) | nothing more | 2.1, 2.2 and part 3 |
| H | [Files, photos and video](branch-h-files-photos-video.md) | nothing more | 2.1, 2.2 and 4.4 |
| I | [Home](branch-i-home.md) | part 5 | parts 3 and 5 |
| J | [Browsers and accounts](branch-j-browsers-and-accounts.md) | nothing more | 3.1 and 3.2 |
| K | [Your own server](branch-k-your-own-server.md) | nothing more | part 4 |

## Alongside

[Alternatives to the base three](alternatives.md), the [twenty short lessons](../lessons/README.md), the
[recipes](../recipes/), the [tool library](../tool-library/index.md) (every tool we tried, with the verdict).
