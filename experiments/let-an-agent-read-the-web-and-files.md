# Let an agent read the web and files

Things we tried and what happened. [All groups](README.md)

## Hand a PDF to a model as the result of a tool call

**Didn't work** (2026-11). Tool: Gemini API, gemini-3.8-flash, free tier. Cost: free tier.

Every call worked, but the model answered with the file's id and never with its text. A second PDF, built correctly by hand, gave the same.

Why, or good to know: The model got the file's address and treated it as a name. Not the PDF's fault: the first one was malformed, the second was not. A paid tier was not tried.

## Host a budgeting program yourself so an agent can answer questions about spending

**Partly worked** (2026-10). Tool: Actual Budget 26.10.0. Cost: free program.

It runs in a container of its own, on the home network only. A skill for the agent was built against a stand-in: three commands work, two are empty. It was never tried against the real server.

Why, or good to know: Docker would not start in that kind of container, so it runs on Node.

## Have a command-line agent read web pages

**Partly worked** (2026-10). Tool: Antigravity CLI (agy) 1.4.12. Cost: not recorded.

That version has no tool to open a page by its address. Its web search tool does read public pages.

Why: reason not recorded.
