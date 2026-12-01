# Look at numbers without fooling yourself

Things we tried and what happened. [All groups](README.md)

## Predict which videos will do well from their features

**Partly worked** (2026-11). Tool: A small regression model on our own numbers. Cost: free.

On 81 videos the prediction fitted at 0.31 when one video was left out at a time, but only 0.20 when the later ones were predicted from the earlier. On another set it was 0.30 and minus 0.07. It is marked not trusted and nothing acts on it.

Why, or good to know: Leaving one out flatters a model. Predicting forward in time is the test that counts.

## Make an agent's runs shorter by not reading two big files every time

**Partly worked** (2026-11). Tool: A script of ours. Cost: free.

The middle run time was 16.1 minutes on 30 October and 8.1 on 12 November, and the task was closed on that. In between it had been 1.8, 2.1, 5.5, 15.8 and 12.6, and a week later 8.5.

Why, or good to know: The number follows how busy the day was, so two days picked out prove nothing. The line of 12 November itself still lists long runs reading both files two to five times. Compare many days, or count the reads.

## Test whether a model keeps every part of a long request and checks itself truthfully

**Worked** (2026-10). Tool: Grok 4.7, a three-minute video script in five parts. Cost: not recorded.

Both times all five parts came, in order, within the word limit (510 and 528 words), and its own check line was right.

Why, or good to know: The same task twice, two weeks apart, so it shows little about other tasks. Nobody had a rule for judging whether the text was good; that was one opinion.

## Test whether a chat agent can make a five-second video

**Didn't work** (2026-10). Tool: Grok Bot. Cost: not recorded.

A clip came back that played for 5.03 seconds with no faults, and we logged the test as passed. The agent's own report says what it was: a stock photo, moved sideways with FFmpeg. No video was generated.

Why, or good to know: We had asked only for a clip that plays. Say how it must be made, and read the report as well as the file. The report also says 1280x720 and the file was 960x540.

## Test that a small model can answer permission questions for a run nobody watches

**Didn't work** (2026-10). Tool: Claude Code 2.1.303 in auto mode, with Haiku 5.5. Cost: not recorded.

The run ended well in 6 seconds, printed OK and asked nothing, on two dates, and we logged it as proof. But the request was only to reply with OK, which needs no permission, so the small model may never have been asked anything.

Why, or good to know: A test must contain the thing it tests: give it a command that has to be allowed and one that has to be refused. What it did show is that the setting starts.

## Test that a file sync works by timing how long the newest file took to arrive

**Didn't work** (2026-10). Tool: A script of ours: Google Drive to a git repository. Cost: free.

The test said all was well on 29 October: the newest file had arrived at once. The sync had been stopped since the day before and stayed stopped for about 46 hours. A test of files that did arrive cannot see the ones that did not.

Why, or good to know: The next idea, the age of the newest commit, also proved nothing: seven hours old only meant that nothing had changed. What did work is a time stamp the sync leaves after every round that ends well. The cause was another push landing during the minute a round takes.

## Give each short video a score before posting, and see if it predicts views

**Didn't work** (2026-10). Tool: An estimate from Meta's TRIBE model (70%) and a hook and pacing rule (30%). Cost: not recorded.

It did not. A score of 79.9 got 62 views and 77.5 got 16, while 66.7 got 562 and 74.6 got 741.

Why, or good to know: Four examples, picked because they stood out. Our notes don't say why the score was wrong.

## Build a small test to choose between ways of searching saved notes

**Partly worked** (2026-10). Tool: Ten made-up notes, five questions and a plain keyword search. Cost: free.

The runner works and the plain keyword search got five of five. So the test was too easy: it cannot tell a better search from the plain one.

Why, or good to know: A test the simplest way already passes chooses nothing. It needs questions that share no words with the note. "Last spring" was matched as words, with no reading of dates.
