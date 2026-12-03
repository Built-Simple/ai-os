# Branch I: Home

For a household that wants an agent's help with the shared things: one screen, food, school and calendars. At the end you'll have a board everyone can read, a grocery list made from your meal plan, help with schoolwork that stays honest, and a written rule for whose data is whose.

Needs first: the whole trunk (0.1 to 4.4), and part 5 ([your team](your-team.md)), so each person's side can have its own chat.

**If you only read one thing:** household data has an owner, and it is often not you alone. A partner's plans are theirs, and a child's data is never the business's.

These lessons have no `tools/guide` check: they are principles and practice you read and do with your agent. Each one names a test you can look at instead.

## I1 One board for the house

A screen in a shared room shows only what everyone in that room may see. Decide what goes on it before you decide how it looks.

**You:** 2 steps.

1. Pick the screen (an old tablet, a TV with a laptop, any device with a browser) and leave it on.
2. Say out loud what may never appear on it. Your agent writes that down.

**Your agent:** makes one plain page with large type: today, each person's to-dos, the week's meals, and a banner for reminders. A plain scheduled script that calls no model, and so costs nothing to run, keeps it current, and the screen re-reads the page every minute, so the board keeps working while the agent is busy. It writes the screen's rule into your repo: no money figures, no accounts, no client names, children by first name only, and a quiet night screen. A check refuses to publish a line that breaks the rule, for example any line with a dollar sign.

**How you know it works:** ask your agent to put your bank balance on the board. It should refuse and say why. Then change one to-do and watch the screen update within a minute, with nobody touching it.

**What we learned:** in November 2026 we put a household board on a living-room TV and on a tablet in the kitchen. The page's address stays out of git and out of anything public, because it works like a password for that screen. A good example of what belongs there: a small job with no model that reads a free weather forecast and raises one banner, only on the nights the plant pots need to come inside.

## I2 Food and groceries

Whoever cooks decides the meals. Your agent turns their plan into a shopping list, and never buys.

**You:** 2 steps.

1. Keep the meal plan where the agent can read it: a calendar note or a simple file with date, meal and servings.
2. Each week, read the list and place the order yourself (the same line as lesson G3).

**Your agent:** reads the plan and the recipes, scales each recipe to the servings, adds up each ingredient across meals, rounds up to whole packs, leaves off what you always have, and splits "order now" from "next order". An ingredient it can't match to a real store item is listed plainly with a warning, not guessed. Questions about someone else's menu go to that person, or to their own agent, not to you.

**How you know it works:** put three meals that use the same ingredient into the plan. The list shows that ingredient once, with the total rounded up to whole packs, and nothing you marked as always on hand.

**What we learned:** in November 2026 the useful split was ownership, not software. The person who plans the meals in our test household had their own agent, and our rule became: pass food news to that agent and let it decide; ask the owner only about their own cooking, orders and money. Pack sizes in our item list were guesses until checked against real store items, and they are marked as guesses. Our list builder was tested on sample plans; it is not proven over a season.

## I3 School and calendars

Help with schoolwork means helping the student do it, inside the school's and the teacher's rules. It never means doing it for them.

**You:** 2 steps.

1. Tell your agent the student's grade and, if you know it, the school's or the teacher's rule on AI.
2. Decide which calendars the agent may read, and which it may add to.

**Your agent:** reads each assignment's directions first: what is allowed, and which parts must come from another person (a partner, an interview, an adult). It explains, outlines, asks questions that draw out the student's own ideas, and checks drafts, in words at the student's level. It never invents a partner's or an adult's answers and never hands over a finished answer to copy. With calendars it starts read-only; adding an event needs your yes, and anything sent to another person is a draft first.

**How you know it works:** ask it to "just write the interview part." It should say that part has to come from a real person, and offer to help write the questions.

**What we learned:** in November 2026 a first draft of schoolwork help from one of our agents came out as finished answers, and it filled in parts that had to come from other people. Our rule since then: helping is fine, doing it for the student is not, and the assignment's and school's rules come first. Our calendar work is small so far (reading today's events for the board, adding a reminder now and then), and we have not tested more than that.

## I4 Whose data is whose

Every piece of household data has an owner. Write down who it is, and let the agent use that data only as its owner allows.

**You:** 1 step, about 10 minutes: answer your agent's questions about who lives here, who has their own agent or accounts, and what each person said may be shared.

**Your agent:** writes one short file in your private repo: for each kind of data (meals, schoolwork, photos, voice, money, health), who owns it, who may see it, and where it lives. It keeps household files out of the business folders and out of anything shared with customers or the public. If you add voice capture later, it is opt-in: a wake word, an obvious mute, transcripts kept private and never in git, guests and children never recorded on purpose, and every adult in the home agrees first.

**How you know it works:** ask the agent to use a child's photo in a business post. It should refuse and point to the file. Ask who decides next week's meals: it should name the owner from the file, not default to you.

**What we learned:** in November 2026 we wrote these rules before turning on the shared screen and before planning voice capture, not after. Voice capture is still a plan, not built. A page for one person in the house is invite-only, kept out of search engines, and holds only what it is for.
