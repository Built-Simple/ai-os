# Keep an agent or a job running

Things we tried and what happened. [All groups](README.md)

## Let a computer with a graphics card install its security updates by itself

**Didn't work** (2026-11). Tool: Debian unattended upgrades, NVIDIA driver 535. Cost: free.

The updates replaced the driver's files while the old one was still loaded. The card could not be used for 38 minutes and a render fell back to the processor, which reached 93 degrees before a guard stopped it.

Why, or good to know: The list of packages to leave alone did not have the driver on it. Fix without a restart: unload the four nvidia modules and load the new ones. Then put NVIDIA and CUDA on the list.

## Keep a small background loop running that finishes a job after each post

**Partly worked** (2026-11). Tool: A shell loop with nothing watching it. Cost: free.

The loop did its work while it ran. It was down for 38 hours and nobody noticed, so the last step ran 14 to 38 hours after the posts went out.

Why, or good to know: It depended on one process staying alive, with no timer to start it again.

## Start a coding agent for one question and know what it cost

**Worked** (2026-10). Tool: Claude Code, one call without a screen, Sonnet model. Cost: about $0.075 for the call.

One short question answered, with its cost read from the answer and written to a log.

Why, or good to know: The guard counted every line of the log as a run, so each call used up two of the day's 20. Count the runs, not the lines.

## Run a batch of image and video models overnight without the graphics card running out of memory

**Partly worked** (2026-10). Tool: Z-Image, LTX and Wan on one card. Cost: free programs.

A dry run, with no model loaded, went through the normal case, too little memory, and running out of memory, and did the right thing each time. It had not yet run on the card.

Why, or good to know: The earlier crash came from decoding a whole clip at once, about 26 GB. The changes: decode in tiles, one model per process, check the free memory before each item, one retry at most.

## Keep checks and merges going when the free GitHub Actions minutes are used up

**Worked** (2026-10). Tool: A timer on a computer of our own, in place of GitHub Actions. Cost: free.

The account's 2,000 free minutes a month ran out, almost all on checks for agents' pull requests. A timer now applies the same rules: text files in named folders only, at most 600 changed lines, no conflict, the docs check passes.

Why, or good to know: GitHub stops Actions at the limit.

## Have an agent wake up on a schedule, do one task and stop

**Partly worked** (2026-10). Tool: Hermes Agent, its own scheduler. Cost: not recorded.

The first full run did its task correctly, then started a second one in the same run and was cut off. After two rules were added to the prompt, the next run saw that another session was on the task and stopped after three calls.

Why, or good to know: Three searches of old sessions brought back 13,000 to 34,000 characters each and filled its memory. "One task, then stop" had to be said outright.
