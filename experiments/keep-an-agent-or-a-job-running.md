# Keep an agent or a job running

Things we tried and what happened. [All groups](README.md)

## Trust an agent's report that a job is running

**Didn't work** (2026-11). Tool: An agent looking after a daily upload. Cost: not recorded.

Three times in two days it said the daily uploads were on track. They had stopped: uploading was a step by hand that nobody was running, and the agent had looked only at a plan, not at the uploads.

Why, or good to know: The status came from memory. The rule since: say "fine" or "done" only after looking at the real output in the last hour, and name what was looked at. A check that is silent when all is well is also silent when it is broken.

## Reach a new model on a free key, by its web address and through a command-line agent

**Worked** (2026-11). Tool: Gemini 4 Hydrogen, free tier; Antigravity CLI (agy). Cost: free tier.

Each way answered a one-word question once: 4.98 seconds by web address, 5.96 through the agent, with no sign-in asked for.

Why, or good to know: The first run through the agent proved nothing: the key was not set, and it had answered through another login. Set the key, run again, and check which one was used. The first stored key had also stopped working and needed a new one. Two one-word answers say nothing about real work.

## Let several waiting jobs share a computer in place of one at a time

**Worked** (2026-11). Tool: A lock script of ours with three places and priorities. Cost: free.

In a simulation with eight jobs the whole round took 15.5 seconds with three places and 41.9 with one. The longest wait was 10.0 seconds against 36.4.

Why, or good to know: Each simulated job only sleeps for 5 seconds, so it says nothing about jobs slowing each other down. One place is kept for short jobs. There is no ageing: a steady stream of high-priority jobs can hold back the rest.

## Let a computer with a graphics card install its security updates by itself

**Didn't work** (2026-11). Tool: Debian unattended upgrades, NVIDIA driver 535. Cost: free.

The updates replaced the driver's files while the old one was still loaded. The card could not be used for 38 minutes and a render fell back to the processor, which reached 93 degrees before a guard stopped it.

Why, or good to know: The list of packages to leave alone did not have the driver on it. Fix without a restart: unload the four nvidia modules and load the new ones. Then put NVIDIA and CUDA on the list.

## Keep a small background loop running that finishes a job after each post

**Partly worked** (2026-11). Tool: A shell loop with nothing watching it. Cost: free.

The loop did its work while it ran. It was down for 38 hours and nobody noticed, so the last step ran 14 to 38 hours after the posts went out.

Why, or good to know: It depended on one process staying alive, with no timer to start it again.

## Call a command-line agent from a script and get one answer back

**Worked** (2026-11). Tool: Antigravity CLI (agy) with gemini-3.8-flash. Cost: not recorded.

The first version guessed where the question goes among the options. With the question as the last argument, right after its own option, one real run gave back the test word whole, with no action refused.

Why, or good to know: The exit code is no guide: this program ends with 0 after some errors, and after a run in which an action was refused. Read the status in its JSON. One short run; the first draft was filed without having been run at all, and said so.

## Start a coding agent for one question and know what it cost

**Worked** (2026-10). Tool: Claude Code, one call without a screen, Sonnet model. Cost: about $0.075 for the call.

One short question answered, with its cost read from the answer and written to a log.

Why, or good to know: The guard counted every line of the log as a run, so each call used up two of the day's 20. Count the runs, not the lines.

## Run one-off research and writing jobs on a command-line agent without watching it

**Partly worked** (2026-10). Tool: Antigravity CLI (agy) 1.4.7. Cost: not recorded.

Of the last ten jobs in the log, six finished on the first try, one was started again after a crash and then finished, and three crashed. The six took 184 minutes in the middle case; five of them say exactly 3 h 04 min.

Why, or good to know: The newest crashes came from prompts that made the agent want a shell command, which a run without a screen refuses by itself. A newer version of the tool changed nothing. Our notes don't say why five times are the same, so don't read them as the time the work took.

## Put an agent's round of checks into one script, so it makes one call in place of six

**Worked** (2026-10). Tool: A script of ours. Cost: free.

One call of about 2 seconds gave all eight answers. Each was compared with its own command and nothing was missing. Later, with fifteen parts, it took 3.5 to 4 seconds and still missed nothing.

Why, or good to know: Compared on quiet days. A crashed job or real new mail was not there to be found, so our notes call that part untested.

## Plan and dry-run an overnight batch of image and video models on one graphics card

**Worked** (2026-10). Tool: Z-Image, LTX and Wan on one card. Cost: free programs.

A dry run, with no model loaded, went through the normal case, too little memory, and running out of memory, and did the right thing each time. It had not yet run on the card.

Why, or good to know: The earlier crash came from decoding a whole clip at once, about 26 GB. The changes: decode in tiles, one model per process, check the free memory before each item, one retry at most.

## Let an agent find something in the settings of an Android phone

**Partly worked** (2026-10). Tool: adb, uiautomator and a script of ours, on a Pixel 7a. Cost: free programs.

It found the version number. The first run took 621 seconds and about 24 model calls, with one wrong tap. With a check of the screen before each tap, three later runs had no wrong tap, and the last took about 16 seconds. One of the three needed a picture of the screen read by hand.

Why, or good to know: After a tap the list of what is on screen can be the old one for many seconds: check for a word only the new page has. The 16 seconds came from asking the phone for the version directly, without the screen, and only a few values can be had that way.

## Let a small agent leave questions in a folder for a stronger one to answer

**Partly worked** (2026-10). Tool: Two agents and a folder of request and answer files. Cost: not recorded.

It worked as a mailbox. Half the answers took longer than about 300 minutes, and on 29 October 4 of 19 had come within the 30 minutes hoped for.

Why, or good to know: Answers come only while a session of the stronger agent is open. When that session was down, questions waited for days.

## Keep checks and merges going when the free GitHub Actions minutes are used up

**Worked** (2026-10). Tool: A timer on a computer of our own, in place of GitHub Actions. Cost: free.

The account's 2,000 free minutes a month ran out, almost all on checks for agents' pull requests. A timer now applies the same rules: text files in named folders only, at most 600 changed lines, no conflict, the docs check passes.

Why, or good to know: GitHub stops Actions at the limit.

## Keep a home computer cool while it renders

**Worked** (2026-10). Tool: A limit on processor speed and on graphics card power. Cost: free.

Uncapped, the processor reaches 95 degrees C within ten seconds of a heavy load. Capped at 4.2 GHz it sits at about 61. Using fewer cores did nothing. A power limit took one graphics card from 81-83 degrees to 68.

Why, or good to know: Those numbers are with working fans. The real fault that day was three cooler fans plugged into a graphics card, which nothing drives on Linux: their lights were on and they did not turn. Look at temperatures before the first heavy job, and print every fan sensor. The limits were lost at restart.

## Have an agent wake up on a schedule, do one task and stop

**Partly worked** (2026-10). Tool: Hermes Agent, its own scheduler. Cost: not recorded.

The first full run did its task correctly, then started a second one in the same run and was cut off. After two rules were added to the prompt, the next run saw that another session was on the task and stopped after three calls.

Why, or good to know: Three searches of old sessions brought back 13,000 to 34,000 characters each and filled its memory. "One task, then stop" had to be said outright.

## Have a script send a message to a phone through Signal

**Partly worked** (2026-10). Tool: signal-cli running as a daemon. Cost: free program.

Two messages were accepted through the daemon's own JSON-RPC address, /api/v1/rpc. Nobody read them on the phone to make sure.

Why, or good to know: The addresses most examples use, /v1/about and /v2/send, belong to another program (a REST bridge) and gave 404. Ask the running program which one it is before writing to it.

## Have a model write the next three small tasks for a goal

**Worked** (2026-10). Tool: Antigravity CLI (agy) with gemini-3.8-flash, twice Claude Sonnet. Cost: not recorded.

24 runs are in the log. In 22 the three tasks were filed, once only one of the three was good enough (one was already done, one was a repeat), and once nothing came out and another agent wrote them.

Why, or good to know: Several runs crashed first and were started again: a run without a screen refuses a shell command, and one read a path that did not exist. Filed is not the same as useful, and nobody counted how many of the tasks helped.

## Choose between two sizes of the same local model for an agent

**Worked** (2026-10). Tool: Qwen3.8-27B, Q8_0 and Q5_K_M, llama.cpp, two RTX 3090. Cost: free models.

Ten fixed prompts, each once per model. The smaller one was 31% faster (37.9 against 28.9 tokens a second) and used about 4.4 GB less on each card. On the seven prompts both answered they were equal, so the smaller one was taken.

Why, or good to know: Two prompts got no answer from either, and one none from the larger, because 700 tokens went on thinking: give a thinking model more room. Ten short prompts say nothing about long jobs.

## Ask several agents the same question: which three changes would make our system do more

**Partly worked** (2026-10). Tool: Gemini, Claude and Grok; a fourth agent had not answered yet. Cost: not recorded.

Of the three changes they agreed on, two were already there. The third needed a person's yes, because it changes how jobs are started.

Why, or good to know: The question described the system in a paragraph. Let one agent check the list against the real system before anyone builds.
