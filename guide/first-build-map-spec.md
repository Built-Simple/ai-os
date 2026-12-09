# Spec: your live map (for your agent to build)

Your agent reads this page and builds the map on your computer. Nothing is hosted anywhere: it's one HTML page and two files
in your repo.

## What it shows

- **Start:** one station, **you**, linked to your one chat (Claude Code, or whichever agent you chose).
- **Grow:** each time you add an agent, a tool (a Git repo, your password vault, a second AI) or a scheduled job, a new station
  appears and links in, with a short animation.
- **Live:** messages and jobs move along the links as dots. They come from a local log file your setup writes. No cloud, no
  server other than one on your own computer that only your browser on that computer can reach.
- **Click to open:** clicking a station opens its link (that agent's chat page, a folder, or a web page). Just a link; the map
  never starts or stops anything.
- **Look:** flat 2D. A theme is optional (one called "industrial" may come later); 3D is a later lesson.

## The two files

`map/agents.json`: who is on the map when it starts.

```json
{
  "stations": [
    {"id": "you",  "name": "You",         "kind": "you"},
    {"id": "chat", "name": "Claude Code", "kind": "chat", "links": ["you"], "open": "https://claude.ai/code"}
  ]
}
```

`map/events.log`: one JSON object per line, added to the end, never rewritten.

```
{"t": "2026-12-09T18:00:00Z", "ev": "add", "id": "repo", "name": "My repo", "kind": "repo", "links": ["chat"], "open": "https://github.com/me/my-ai-os"}
{"t": "2026-12-09T18:00:05Z", "ev": "msg", "from": "you", "to": "chat"}
{"t": "2026-12-09T18:00:09Z", "ev": "job", "from": "chat", "to": "repo"}
{"t": "2026-12-09T19:00:00Z", "ev": "remove", "id": "repo"}
```

- `ev` is one of `add`, `msg`, `job`, `remove`. Any other line is skipped.
- `kind` is one of `you`, `chat`, `agent`, `tool`, `vault`, `repo`, `job`. Anything else shows as `tool`.
- `links` lists the stations it connects to; it must name stations already on the map.
- `msg` and `job` move one dot from `from` to `to` along their link (a job dot looks different from a message dot).

## The privacy rule (the one part that is not optional)

The map shows **names and kinds only**. It never shows, stores or sends message text, file contents, keys, tokens or
passwords. Concretely:

- A line may hold only the fields named above. A line with any other field (for example `text`, `body`, `key`, `token`,
  `password`, `secret`) is skipped whole, and the page counts how many it skipped in a corner.
- Names are cut to 40 characters.
- `open` is used only if it starts with `https://`, `http://localhost`, `http://127.0.0.1` or `file://`; anything else is not a
  link.
- The page fetches only `agents.json` and `events.log` from the same folder. No other address, no fonts or scripts from the web.

## Writing the log

Whatever adds something to your setup adds one `add` line; when you ask your agent to set up a new tool, it adds the line
too. Messages and jobs: if your agent has hooks (Claude Code does), one hook can add a `msg` line each time you send a
message, from `you` to `chat`, with no text in it. A scheduled job adds a `job` line when it runs. Each writer only appends.

## Running it

From your repo: `python3 -m http.server 8765 --bind 127.0.0.1 --directory map`, then open `http://127.0.0.1:8765/map.html`.
The page reads `events.log` again every 2 seconds and plays only the new lines. `--bind 127.0.0.1` keeps it to this computer.

## Limits

- The page is **one HTML file, under 300 lines**, with no build step and nothing to install.
- It works with 1 station and with 40.
- If `events.log` is missing or a line is broken, the map still shows `agents.json` and says what it skipped.
