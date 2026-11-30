# Claude Code agent team setup: one main chat, project chats, no work from you

Your agent sets up a main chat and a chat for each of your projects, all on your own computer and all reachable from your phone. They
start when you sign in, come back after a crash or a restart as the same conversations, and one command removes it all.

> **Not proven on a real computer yet.** Tested with stand-ins for Claude Code, systemd and launchd on Linux (2026-11-28). Windows is a
> design: the commands are shown and nothing can run them. What we know from Anthropic's pages was read on 2026-11-28.

## You

**2 steps, and only because nobody should do them for you.**

1. Say what the main chat is called (or keep "Main").
2. In your own terminal, once: `python3 tools/team hello`. It opens each chat; Claude Code asks you itself whether to trust the folder
   and turn on Remote Control. Answer, say hello, type `/exit`. Chrome is off; to use it, see *Good to know*.

## Your agent

1. Writes `config/team.json` from your intake: one main chat, at most seven project chats.
2. Runs `python3 tools/team plan` and shows you: every file, every command, and the undo for each.
3. Runs `python3 tools/team up`. It refuses until the deny rules (1.3) and the right GitHub account (2.1) pass, as root (`hello` and `run` too), or if a file it
   would write is there and isn't its own.

## What it makes

| | Linux (and WSL with systemd) | Mac | Windows |
|---|---|---|---|
| For each chat | a user unit in `~/.config/systemd/user/` | a LaunchAgent in `~/Library/LaunchAgents/` | a logon task, no administrator (**design only**) |
| Starts | when you sign in | when you sign in | when you sign in |
| After a crash | again after 10 s, waiting longer each time up to 5 minutes | the same | the task's own restart, 1 minute |
| Undo | `team down` | `team down` | `schtasks /Delete` (shown by `plan`) |

Each chat runs `claude --resume <its id> --permission-mode default --remote-control "<name>"` in this folder. The first time it's
`--session-id <its id>` in place of `--resume`. **We choose the ids**, one per chat, so the conversation is the same one next month.
(Anthropic's page says `claude remote-control --session-id` brings a session back for about four hours after it stopped. That isn't
enough for a computer that's off overnight, so this doesn't use it.) The ids are kept in `local/team/`, out of git. What a chat says isn't logged.

## Check

```
python3 tools/team status
```

Then the real one: **restart the computer, sign in, and run it again.** Every chat has to be running with a conversation to come back to,
and answer you from your phone. The command can't see that last part. You can.

## Undo

```
python3 tools/team down
```

It stops the chats and removes the files `up` made, recognised by name and by a mark inside. It doesn't need Claude Code on the PATH or
`config/team.json`: it finds this folder's chat files from their names, and leaves any file without our mark alone. Your conversations, your files and the ids
stay, so `up` brings the same chats back.

## Good to know

- **Permission questions stay on.** A chat that needs a yes waits, and you can answer from your phone. Nothing here turns that off.
- **Chrome is off.** To let the chats use your browser, signed in as you, put one setting in `config/team.json`: `"chrome": true`,
  install Anthropic's extension and sign in to it. The chats then run with `--chrome`; Claude Code still asks before it acts on a site
  you haven't allowed. It doesn't work inside WSL, so there it stays off. Take the setting out to turn it off again.
- **All chats share one folder.** Each keeps to its own project file and commits only its own files. Two editing one file at once can collide.
- **Every chat uses your plan.** There is no spend cap in this. Claude Code's `--max-budget-usd` works only for one-off print runs.
- **Remote Control needs a Pro, Max, Ultra, Team or Enterprise plan**, not an API key; on Team and Enterprise an owner has to turn it on.
- This isn't Claude Code's own "agent teams" feature, which is experimental and doesn't bring teammates back after a restart.

## What broke for us

**November 2026.** Remote Control sessions started under a service stopped at "Trust this folder?" where nobody could see the question.
So `team` waits, and says so, until you have said hello.
