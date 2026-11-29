# Exercise 1: your first AI OS repo

*About 30 to 45 minutes. You do this with your own agent.*

## The goal

End with a private repo that is yours, one CLI agent harness installed on a machine you control, and a short note in
the repo, written by your agent, saying what you want your AI OS to do.

## Steps

1. **Pick a machine.** Any computer you control: a spare laptop, a mini PC, a small cloud server, or the computer you
   are on. Linux or macOS is simplest. You need a terminal, `git` and internet access.
2. **Make your repo.** On GitHub, open this template repo and choose "Use this template", then "Create a new
   repository". Name it anything. Set it to **Private**. Clone it to your machine.
3. **Install one harness.** Pick one CLI agent harness and install it by its own instructions. Claude Code is the
   reference, so choose it if you have no preference. Sign in with your own account or key. Never paste a key into a
   file in the repo.
4. **Open the harness in the repo folder** and ask it to do the next step.
5. **Ask your agent to write the note.** Tell it, in your own words, what you want your AI OS to do. Ask it to write
   one paragraph, "What I want my AI OS to do", to the file `notes/what-i-want.md`, then commit it.

## Done when

Your agent can check every line itself. Ask it to run these and report yes or no:

- [ ] The repo exists on GitHub and is private. (`gh repo view --json isPrivate` shows `true`, or the repo page shows
      a "Private" label.)
- [ ] The repo is cloned on the machine and `git status` runs inside it with no error.
- [ ] The harness runs: `<harness command> --version` prints a version and exits cleanly. (For Claude Code:
      `claude --version`.)
- [ ] The file `notes/what-i-want.md` exists and has one paragraph of at least two sentences.
- [ ] The note is committed: `git log -1 -- notes/what-i-want.md` shows a commit.
- [ ] No key, password or token appears in the repo. (Look yourself, or ask your agent to list files that hold anything shaped like a key, by file name only. Do not give your agent the key or password to search for.)

When every box is yes, post "done" in the community, with the harness you chose. Do not post the note's text if it
has anything private in it.

## If a step fails

- **No GitHub account or no `gh` tool.** Make the repo in the browser and clone with `git clone <your repo URL>`. If
  that fails, ask your agent to read the error and fix your git sign-in. Do not paste tokens into chat.
- **The repo shows as public.** Open the repo's Settings, find "Danger Zone", and choose "Change visibility" to
  private. Then re-check.
- **The harness will not install.** Read its own install page, check your Node or Python version, and try again. If
  it still fails, use the free-forever alternative in `alternatives.md`.
- **`--version` prints nothing or "not found".** The install folder is not on your path. Open a new terminal, or ask
  your agent to add the folder to your path.
- **The agent cannot write the file.** Check you opened the harness inside the repo folder, and that it is allowed to
  edit files. Then ask again.
- **The commit fails.** Run `git config user.name` and `git config user.email`. If they are empty, set them.
- **Still stuck.** Ask in `questions` with the exact error text. An AI assistant answers first and says so. It passes
  what it cannot answer to the team.
