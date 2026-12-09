# Your first build: a live map of your AI business

The first thing your agent builds for you is a map of your own setup that grows as it does. It starts as one dot (you)
linked to your one chat. Each time you add an agent, a tool (a Git repo, your password vault, a second AI) or a scheduled
job, a new station appears and links in. When you send a message or a job runs, a dot moves along the line.

Nothing is hosted for you: your agent builds it, on your computer, from a spec. It's one web page and two small files in
your repo, and it shows names and kinds only, never what anyone wrote.

**Opens after:** lesson 2.2 (your private repo). Best after 3.1, so your vault can be on it.

## What you do

1. In your repo, start your agent and paste this:

   ```
   Read guide/first-build-map-spec.md and build the live map it describes, in a folder called map/ in this repo.
   Start agents.json with just me and this chat. Add one events.log line each time you set something up for me from now
   on. Then show me how to open it. Keep map.html under 300 lines, and follow the privacy rule in the spec exactly.
   ```

2. It writes `map/map.html`, `map/agents.json` and `map/events.log`, and tells you the one command that opens it
   (a small web server that only your own computer can reach).
3. Open it. You should see two stations: **You** and your chat, linked.
4. Ask your agent to set up one more thing you'd use anyway (your vault from lesson 3.1 is a good one). Watch it appear.

## What "done" looks like

- The map opens in your browser from your own computer, with you and your chat on it.
- One more station appeared while you watched, linked to the right thing.
- Sending your agent a message moves a dot from **You** to your chat, if it set up the hook for that (Claude Code can; ask it).
- Clicking your chat's station opens its page.
- Open `map/events.log`: it holds names, kinds and times only. No message text, no keys, no passwords. If you see any, tell
  your agent it broke the spec's privacy rule.

## If you're stuck

`guide/answers/first-build-map/` holds a reference map we built and ran against a sample log (one HTML file, a sample
`agents.json` and `events.log`). Look at it if your agent's version doesn't work; it isn't meant to replace your own. We ran
it in Chromium on Linux.

**What we haven't tested:** someone new doing this lesson on their own computer, the hook that logs your messages, and
browsers other than Chromium.

## Make it look like yours

The plain map is the start, not the look. Ask your agent for a skin, in your own words: for example, a steampunk factory floor
where each agent is a machine and messages travel through brass pipes. That's the **industrial** skin, and it's optional.
Same files, same privacy rule; only the look changes. A 3D version is a later lesson.
