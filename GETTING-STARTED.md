# Getting started

## The order, in three steps

1. Install Claude Code and sign in ([guide lesson 1.1](guide/1.1-install-claude-code.md)).
2. Run the installer below. It makes your own private repo in a folder called `my-ai-os` in your home folder (`~/my-ai-os`).
3. Go into that folder, start your agent and say **"continue the guide"**:

   ```
   cd ~/my-ai-os
   claude
   ```

   Then type: continue the guide. From here your agent takes you through every lesson, including the interview.

**Opening a terminal.** Every command on these pages is typed in a terminal: paste one line, press Enter, and wait for it to
finish before the next. Mac: press Cmd+Space, type "Terminal", press Enter. Ubuntu: press Ctrl+Alt+T. Windows: the "Ubuntu"
app (see the next box).

**On Windows (untested).** Windows works only through WSL, a Linux that runs inside Windows, and nobody has tried this guide on it yet.
Right-click PowerShell, choose "Run as administrator", type `wsl --install` and press Enter. Restart the computer when it asks.
Then open **Ubuntu** from the Start menu, choose a user name and password for it, and do everything on these pages in that
Ubuntu window, not in PowerShell. Plain Windows isn't supported yet.

## What this is

AI OS is a document package and some tools. It holds tools and recipes we have built, and five workflows we tested that
aren't ready yet, put in a repo instead of being left inside a chat app. Each workflow's README has a Proof section; where we don't
have a clean, dated run to show, it says so.

The point: get your chats and your work out of a company's chat app and onto **your own computer, in a repo you own**. Your rules, your memory and your to-dos are plain Markdown files.
Any agent you point at the folder starts the day knowing who it works for and what is next.

It is free. You sign in to your own accounts yourself; nothing else needs setting up beforehand. You pay only if you want help
setting it up.

## What you need: the free base

The base is three things on **a computer you own** (Linux is tested with stand-ins; macOS has **not been tested on a real Mac**, see `docs/macos-notes.md`; Windows only through WSL, untested, see the box above):

1. **Bitwarden**, your password manager (optional until part 3 of the guide, which needs its command-line tool too; the installer doesn't
   ask for it and the doctor only mentions it): the place your passwords stay, so none has to go into a chat. Lesson 3.2 shows a program
   using one test password that nobody sees. A tool for your real logins, day to day, isn't in the template yet. It's free, and
   you can host it yourself later if you want.
2. **Claude Code**, the agent. It's our current pick; the installer also takes `codex`, `gemini`, `opencode` and `goose`, which nobody has tried with it yet. **Claude Code needs a paid Claude plan or a
   pay-as-you-go account: the free claude.ai plan does not include it.** The other two have free plans. You sign
   in to your own AI plan yourself (for example Claude Pro); we never see it. To have it come back by itself after a
   crash or a restart, see `recipes/remote-control/` (tested with stand-ins on Linux; macOS untested).
3. **GitHub**, with two repos: **this one**, our public docs and workflows that you read from, and **your own private
   starter repo**, made from it, that you build in.

Your sign-ins stay connected on your computer. (GitHub hosts your repo, the agent sends your prompts to its AI
provider, and a hosted Bitwarden vault holds your encrypted passwords.) If you switch to another AI company's model, or to a local
model, your rules, memory, workflows and connections stay where they are.

## The one command

Download the installer, read it if you like, then run it:

```
curl -fsSL https://raw.githubusercontent.com/Built-Simple/ai-os/main/install.sh -o install.sh
bash install.sh
```

"curl: command not found"? On Ubuntu or WSL run `sudo apt install curl` first (it asks for your computer password), then the two lines again.

(Add `--dry-run` to see what it would do without changing anything. You can run it as many times as you like.)

On a new computer, `git` doesn't know who you are yet. You don't need to set that up beforehand: the installer stops and prints
two `git config` lines with GitHub's no-reply address for your own account already filled in (so your real email stays out of every
commit). Copy those two lines, run them, and run the installer again.

On Debian, Ubuntu or WSL, install the GitHub CLI from GitHub's own Linux install page and not the one your system packages: GitHub
says its 2.45 and 2.46 are broken. Open https://github.com/cli/cli/blob/trunk/docs/install_linux.md#debian (the "Linux - apt (Debian, Ubuntu)" link on
https://cli.github.com), copy the whole box under "Debian" ("To install"; it covers Ubuntu Linux and WSL too), paste it into your
terminal and press Enter. It asks for your computer password.

The installer checks for `git` and the GitHub CLI and tells you exactly how to install them if they are missing. It makes your
private repo from the template, copies the rules templates into place, prints the install command of your agent program (Claude Code, for example) for
you to run, and finishes by running `aios-doctor`. It never asks for a password or token. Before it makes
your repo it shows which GitHub account is signed in and stops unless you type that name and a short code yourself. When it needs you to sign in
(`gh auth login --hostname github.com --web --git-protocol https`, your agent program), it stops and tells you the command; you run it and run the installer again.
If GitHub's sign-in asks "Authenticate Git with your GitHub credentials?", answer Yes, or saving your work to GitHub fails later.
No browser on this computer (a server, or WSL)? It prints a web address and a short code: open the address on your phone or laptop and type the code. The same goes for signing in to Claude Code.

## What "done" looks like

- `tools/aios-doctor` prints **All required checks passed**.
- Your repo is private on GitHub and has nothing unpushed. That push is your backup.
- `CLAUDE.md` and `AGENTS.md` have no blanks left. You don't fill them by hand: in `~/my-ai-os`, start your agent and say
  **"continue the guide"**. Lesson 0.3 interviews you (from `setup/intake.md`) and the answers fill both files.

That is the base, and it stands on its own. No starter workflow is ready yet: we tested five, and `workflows/README.md`
says what went wrong with each.

## If the doctor says something is wrong

Each problem has one fix line under it. Do them top to bottom and run `tools/aios-doctor` again. It prints names and
versions only, never a token or the contents of your files. Still stuck? Open an issue on the repo, or see the next
section.

## Paid help

Want paid setup help, in person in Las Vegas or remote? Open an issue and ask, and we reply there. Some
workflows are **set-and-forget** (one right result that code checks, like a spreadsheet going into a database, with every
row counted): we set them up and they work. Others are **made with you** (the result depends on your taste, like video or posts): we set them up
and tune them with you, because only you know what good looks like.

## What to read next

In `~/my-ai-os`, start your agent and say **"continue the guide"** (`guide/README.md`). Or read: `workflows/README.md` (the starter workflows: none ready yet, and why), `lessons/README.md` (twenty short lessons on running agents safely),
`recipes/` (a mailbox for your agents, a free CRM, Drive for big files, a weekly reorder check), `tool-library/` (every tool we tried, with verdicts and lessons).
