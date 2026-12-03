# Branch K: Your own server

For someone willing to leave a computer on all the time, at home or as a small cloud server, so agents, timers and maybe a graphics card can work while they don't. At the end you'll know where each job runs, have checks that cost no tokens doing the watching, and a machine that stays cool and stays private.

Needs first: the whole trunk (0.1 to 4.4). It relies most on part 4, make it stay up (which builds on `recipes/remote-control/`).

**If you only read one thing:** a server's own name and address never go in anything public, and nothing heavy runs without something watching the heat.

These lessons have no `tools/guide` check: they are principles and practice you read and do with your agent. Each one names a test you can look at instead.

## K1 An old PC or a cheap VPS

Start with the fewest machines that do the job, and keep one list of what runs where. Every extra machine is one more thing to update, back up and watch.

**You:** 2 steps.

1. Choose: a spare PC at home (no new bill if you have one, your electricity, your data stays in the house) or a small cloud server (a monthly bill, a public address, no fans to worry about).
2. Do the install and the first sign-in yourself. Your agent gives you the steps.

**Your agent:** writes one private file (`docs/live-facts.md`, lesson 2.4) that lists each machine: what it is for, what runs on it, how to reach it, each line dated. It keeps the machine's name and address in that private file only, never in a commit message, a public page or a chat it shares.

**How you know it works:** ask "what runs where?" It answers from the file, with a date on every line, and the file is in your private repo.

**What we learned:** we ran several machines until the middle of 2026, then in July 2026 wiped all but one machine at home and one cloud server. Fewer machines meant one list we could keep true. We also decided to keep other people's workloads off the machine that holds our own files.

## K2 Containers and what goes where

Give each job its own small box, a container, so one job can't read, fill or break another's. Throwaway work gets a throwaway box, and cleanup only deletes what it made.

**You:** 0 steps. Approve the first container setup if your agent asks.

**Your agent:** puts each long-lived service in its own container with only the folders and network it needs, and writes each one into live facts. It starts a fresh throwaway container for each test run. Cleanup code records what it created and removes only that, never "everything in the temp folder". When a deletion is refused, it stops and reports, and never tries the same deletion another way (lesson 3 in `lessons/`).

**How you know it works:** run two test jobs at once. Each has its own box and both pass. Afterwards the shared temporary folder still holds every file it held before.

**What we learned:** in November 2026 two of our workers shared one test container, each one's cleanup broke the other's run, and for a while it looked like flaky tests. In December 2026 a test's cleanup deleted part of a shared temporary folder it had not created. Both were the same mistake: cleanup that assumes it owns a place it shares. Since then each worker gets its own box, and cleanup removes only the paths it wrote down.

## K3 Timers that cost no tokens

Let plain scheduled scripts do the watching, and wake the model only when something changed. Most checks find nothing, and finding nothing should be free.

**You:** 0 steps.

**Your agent:** turns each routine check (new mail, a site still up, disk space, a forecast) into a small script on a system timer (on Linux, systemd: the part of the system that starts services and runs scheduled jobs) that calls no model. The script writes its result to a file. Only when something changed does it wake the agent, and the wake carries counts, ids and file paths, never text copied from an email or a web page, because whatever reads the wake can act. A check that fails three times in a row wakes the agent too, so a broken check isn't mistaken for a quiet one.

**How you know it works:** list the timers (on Linux, `systemctl list-timers` prints them): each check is there with its last run time. Make one check see a change, for example a test file where it looks, and the agent is woken once, not on every run after.

**What we learned:** in November 2026 we moved about sixteen routine model wake-ups a day onto plain timers. Most of those wake-ups had found nothing, and each cost a full model run. The wake path itself can fail quietly (the story is in lesson 4.3), so it now gets a daily test wake that must arrive.

## K4 GPUs at home

One heavy job at a time per machine, through one queue, with the temperatures watched. Never let automatic updates replace a graphics driver under a running job.

**You:** 1 step. Decide whether security updates install themselves (we say yes, with the graphics driver held back), and look at the heat numbers once before the first long job.

**Your agent:** sends every heavy job through one queue that runs one job per card and runs a whole-machine job alone. It checks processor and card temperatures and every fan sensor before and during long jobs, stops at a limit you set, and keeps the power and speed caps in a file that is applied again at each restart. Test loops count as heavy jobs too. It holds the graphics driver out of automatic updates and updates it on purpose, at a moment with nothing running, then checks the card is seen.

**How you know it works:** submit two jobs that each want the whole card: the second waits. Run the driver's status tool (`nvidia-smi` for NVIDIA cards): it shows the card and no version mismatch.

**What we learned:** the automatic driver update that started this rule is told in lesson 4.3. In November 2026, agents each grabbing the card in their own loop left jobs stranded, and two overlapping jobs ran the machine out of memory: one queue fixed both. In October 2026 the real heat fault was cooler fans that were lit but not turning.

## K5 Watching it

Watch with checks that prove something is alive, not checks that are merely quiet. When you know some automation misbehaves, stop it first, in the reversible direction, then tell people.

**You:** 1 step. Decide what wakes you (a phone notice, a line on a board) and what only goes in a log.

**Your agent:** runs small no-model checks: each job writes a time stamp after every good round, and a check looks at its age. It restarts a service only when its process is dead, never because it is quiet (`recipes/remote-control/`). It reviews what is reachable from the internet and closes anything public that doesn't need to be. Before you do something that will wake automation known to misbehave, it pauses that automation (disable, not delete), tells you how to turn it back on, and checks right after (lesson 14 in `lessons/`).

**How you know it works:** stop one job on purpose. The check reports it as stale within its window and names the job and since when, and nothing restarts a quiet but healthy job.

**What we learned:** in October 2026 a reply job we knew misbehaved was woken by an unrelated change and posted a burst of public replies within half an hour, which then had to be taken down. We had warned; pausing it first would have prevented it. The same autumn our reachability review closed several public endpoints that nothing needed.
