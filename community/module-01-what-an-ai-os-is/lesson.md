# Module 1: What an AI OS is (past the app)

*Free. About 7 minutes.*

## The problem with AI that lives in an app

Most people meet AI in an app or a web page. You type, it answers. That works for a question. It stops working when
you want the AI to do real work for you every day.

Here is why. In an app, your setup lives inside someone else's harness. Your instructions, its memory of you, the
tools it can use and the logins it needs all sit in the vendor's product. You cannot move them. You cannot add a tool
the vendor did not plan for. You cannot point a different model at the same setup. If the app changes, your setup
changes with it.

An AI OS is the other way round. You own the setup. The AI plugs into it.

## What an AI OS is

An AI OS is four plain things:

1. **A computer.** A cloud server, a spare laptop, a mini PC. Any machine you control.
2. **A GitHub repo.** Your rules, your memory, your to-do list and your notes, as Markdown files you own.
3. **A CLI agent.** A command-line AI agent that can read files, run commands and edit the repo. Claude Code is one.
4. **A secrets path.** A safe way for the agent to *use* a password or key without ever *reading* it.

The base we suggest is **Bitwarden** (the secrets path), **Claude Code** (the agent) and **GitHub** (the repos). Bitwarden
and GitHub have free plans. Claude Code needs a paid Claude plan or a pay-as-you-go account. Your setup lives in files you own (your repo and your machine), so you can switch to another model,
even a local one, without losing it. (The services still see what you send them: GitHub hosts the repo, the agent sends
your prompts to its AI provider, and a hosted vault holds your encrypted passwords.)

That is the whole base. It is very basic on purpose. It ships with nothing configured and lots of ideas. You decide
what it does. You add whatever you want, whenever you want.

## The five core pieces

On top of the four things, the template describes five core pieces. One line each:

1. **Git as the bus.** The repo is the agents' shared memory and message board. Hand-offs and open loops live there.
2. **Drive for big files.** Any cloud drive (through rclone) holds media and backups that do not belong in git.
3. **An agent email account.** The agent gets its own mailbox, and every account is opened like a new employee's.
4. **Remote control.** You drive the agent from your phone, with auto-restart and a rescue session.
5. **The secrets path.** Keys are used without being read, with a doctor check and an encrypted backup.

## What runs today, and what does not

Honesty matters here. The template is a preview and has not been installed from scratch on a fresh machine yet. Here
is where each piece stands:

- **Git as the bus:** the method was in daily use by us before this repo was written. The generalised recipe in this repo has not been
  installed fresh.
- **Drive for big files:** in daily use as a sync wrapper. The generalised copy tool has not run on a fresh box.
- **Agent email and new-employee accounts:** in use as a method. The generalised recipes have not been followed by
  someone new.
- **Remote control:** the recipe is in this repo, tested with stand-ins on Linux. It has not been run on a fresh
  machine, and macOS is untested.
- **Secrets path:** the secrets tools are in use. The doctor (`tools/aios-doctor`) is built and checks that a password
  manager is there; it has not been run on a real fresh machine yet.

So some of this is proven in use and some is a recipe or a design. We will say which, every time.

## Any harness

The AI OS does not care which agent you use. Claude Code, OpenAI's Codex CLI and an open agent running a local model
can all read the same repo. Each has its own instruction file, and the template shows how to make them all from one
source of rules.

**Claude Code is the reference.** It is the one the method was built with, so it is the default and the best
tested. Other harnesses are previews until someone runs them on a real machine. A local model is a good choice if you
want everything on your own hardware. What the model can do depends on the model.

What does not count: a vendor's web chat or phone app. The point is to leave the app, so the agent has to be one you
run on your machine.

## Who it is for

It is made for people who want to take their AI past the app.

If you have ever thought "I wish it could also do this" and the app said no, this is for you. You are not waiting
for a feature. You write it, or your agent does.

## What it is NOT

- **Not a chatbot.** It is a setup that your agent works inside.
- **Not a hosted service.** It runs on your machine and your repo. Your files sit in a repo you own.
- **Not one vendor.** You pick the harness, the model, the drive and the vault. Each one has a free-forever or
  swap-in alternative.
- **Not finished.** It is a preview. Expect rough edges and check each step yourself.
- **Not compliance advice.** If you handle regulated data, your own counsel decides what is allowed.

## A working example

Built Simple is a company run with AI agents. It is the working example of this method: the same ideas, in daily
use. You will not see its private files here. You get the clean template and you build your own.

## Your turn

Do the exercise. It takes about 30 to 45 minutes. You will pick a machine, make your private repo from the template,
install one harness and have your agent write down what you want your AI OS to do. Next week: git as the bus.
