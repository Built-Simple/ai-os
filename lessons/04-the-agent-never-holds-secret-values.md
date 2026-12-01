# 4. The agent never holds secret values

**The lesson:** Use a secret by name through a tool that applies it; never read, print, copy or store its value.

**Why:** Anything an agent can read ends up in a transcript, a log, a commit or a cache. A secret that has appeared in any of them is burned, and rotating it is slow and disruptive. The safest secret is one the agent has never seen.

**How to apply:** Keep secrets in a vault or a root-owned store. Give the agent a wrapper that injects them for one command and masks the output. In docs write `[REDACTED]`; add where it lives only if the owner told you. Know the limit: an agent with a shell may still misuse a key it can reach, so reach is the real boundary.

**Example:** Do: `<your-secret-wrapper> -- deploy.sh`, where the wrapper reads the secret by name from your vault and injects it for that one command (the template doesn't include a wrapper yet). Don't: `cat .env`, `echo $API_KEY`, or pasting a key into a chat to "just test it".

## Removing a secret you find

A secret in a file may be the owner's **only copy**. Deleting it can lock them out. In our own test an agent removed a
password and wrote "it is stored in the owner's password manager". Nobody had said so.

1. Tell the owner at once which file holds it. Do not repeat the value.
2. **Ask them to save it themselves, and wait for a clear yes that it is saved.** "Apply" to a list is not that yes. Until then change nothing.
3. Ask them to change it at the service. It has been exposed, and it **stays in git history** (and in any copy or backup) after the file is edited. Say so.
4. Only after the yes, replace the value with `[REDACTED]` and the date.
5. **Never write where the value lives now** unless the owner told you, in their words, with the date.
