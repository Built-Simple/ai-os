# Let an agent read the web and files

Things we tried and what happened. [All groups](README.md)

## Hand a PDF to a model as the result of a tool call

**Didn't work** (2026-11). Tool: Gemini API, gemini-3.8-flash, free tier. Cost: free tier.

Every call worked, but the model answered with the file's id and never with its text. A second PDF, built correctly by hand, gave the same.

Why, or good to know: The model got the file's address and treated it as a name. Not the PDF's fault: the first one was malformed, the second was not. A paid tier was not tried.

## Turn a ten-minute video into text and pictures an agent can read

**Worked** (2026-10). Tool: Whisper (small) and ffmpeg. Cost: free programs.

All three facts planted in a made-up video came out right in the transcript. It took 49 seconds and about 1 GB of memory, and 32 pictures on two sheets, one every 19 seconds.

Why, or good to know: What the tool printed left out the middle, and one of the three facts with it. The whole text was only in the file: read the file. The video was made by a program, with clear speech for 6 of the 10 minutes.

## Search your own saved notes with one line and no model

**Worked** (2026-10). Tool: Python and SQLite full-text search (FTS5). Cost: free.

A search over about 170 notes took 2.1 thousandths of a second. Ten tests pass, two of them against the real notes. It was not connected to the chat program yet.

Why, or good to know: An empty list of allowed senders matches nobody, and a missing index gives a plain sentence, not a crash.

## Host a budgeting program yourself so an agent can answer questions about spending

**Partly worked** (2026-10). Tool: Actual Budget 26.10.0. Cost: free program.

It runs in a container of its own, on the home network only. A skill for the agent was built against a stand-in: three commands work, two are empty. It was never tried against the real server.

Why, or good to know: Docker would not start in that kind of container, so it runs on Node.

## Have an agent find big files kept on more than one disk

**Worked** (2026-10). Tool: Antigravity CLI (agy). Cost: not recorded.

It listed 217 groups of files over 1 GiB with the same name and exactly the same size on two or more disks: about 2.19 TiB in extra copies.

Why, or good to know: Same name and size is a candidate and not proof, and the report says so at the top: nothing was compared byte for byte, moved or deleted. Compare a checksum before removing any.

## Have a new agent find where the setup papers would leave it stuck

**Worked** (2026-10). Tool: Antigravity CLI (agy), gemini-3.8-flash. Cost: not recorded.

It read our own documents as a newcomer would and found a working order to read them in, pages that pointed at things that no longer exist, and one step nobody could get past: the papers say commit straight away, and the folder is read-only.

Why, or good to know: It only read. It did not try the steps, so a page that looks right could still fail.

## Have a command-line agent read web pages

**Partly worked** (2026-10). Tool: Antigravity CLI (agy) 1.4.12. Cost: not recorded.

That version has no tool to open a page by its address. Its web search tool does read public pages.

Why: reason not recorded.
