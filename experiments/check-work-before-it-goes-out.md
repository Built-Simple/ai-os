# Check work before it goes out

Things we tried and what happened. [All groups](README.md)

## Try a model as the fact checker on three drafts

**Worked** (2026-11). Tool: Gemini, a script of ours. Cost: not recorded.

It passed a true draft, failed one with a wrong number planted in it, and failed a claim with no source, in half a minute to three minutes each.

Why, or good to know: Three live checks, on our own pages only. 32 tests pass. It was not in daily use yet.

## Make a script the first gate a finished video must pass

**Partly worked** (2026-11). Tool: A script of ours: score, spelling, size, loudness, black and frozen parts. Cost: not recorded.

Of 229 check files on hand, 149 pass and 80 fail (65%). A video that fails cannot be approved by the normal command, and approval is tied to the exact file, so a new render must be approved again.

Why, or good to know: Some of the 229 belong to old versions that were replaced, so 65% is not a first-try rate, though our own table calls it that. Nobody counted how many failures were real faults, or what the script missed. A person still looks at six frames before saying yes.

## Find parts that overlap in a 3D model before rendering it

**Partly worked** (2026-11). Tool: Blender, a script of ours. Cost: free program.

The old check passed models that a person could see were wrong. The strict one found 508 overlaps in one model of 862 parts. A render is now refused until someone has looked at close-up pictures of the finished model and said so.

Why, or good to know: The old one allowed pairs by wildcard, called every contact under 2 cm a fit, looked at one pose only, and compared nothing with real sizes.

## Check a domain's new DNS records by asking the new name servers before switching

**Didn't work** (2026-11). Tool: Cloudflare, two accounts. Cost: free.

Every Cloudflare name server we asked, an unrelated one as well, gave the records of the zone in use now, not of the new one waiting. So asking them before the switch shows the old records, and comparing the two pairs after it proves nothing.

Why, or good to know: Compare the records through the API, and put one marker record only in the new zone. This was found while planning: the move itself had not been made.

## Try a deploy checklist that a program enforces, on an old change

**Partly worked** (2026-10). Tool: A script of ours and Gemini as the reviewer. Cost: not recorded.

The checklist said no, as it should: four of its five points could not be shown. The reviewing model said PASS and in the same line described a bug it had found.

Why, or good to know: A verdict and its reason can contradict each other, so read both. The reviewer had also been given only part of the change, because the worker could not save the whole of it.

## Stop a to-do item from being ticked as done when it is not

**Worked** (2026-10). Tool: A script of ours that reads the report and the main branch. Cost: free.

Tried on copies of six old cases. It refused four, asked a person to confirm one, and ticked one, which is what we wanted for each. 42 tests pass.

Why, or good to know: It looks for a last line that says PASS and for every named file on the main branch. PASS shows only that the worker finished. Four older tests were changed to supply that line. One case depends on words in the title, and one ticks because a file name matches without its folder.

## Stop a text check from failing videos for words in old photos

**Partly worked** (2026-10). Tool: A script of ours with OCR. Cost: free.

Words found inside real old photos no longer count as mistakes. Ten earlier videos scored again: 3 passed, up from 1.

Why, or good to know: The other seven still failed, on faults of the AI pictures or garbled text in them, as they should. Only ten videos, all known beforehand.

## Prove that a Python web app installs and passes its tests on a clean machine

**Worked** (2026-09). Tool: GitHub Actions, pytest; passlib 1.7.4, bcrypt 3.2.2. Cost: not recorded.

The tests went green, and the clean install showed what the running server had hidden: five packages missing from the requirements, and bcrypt not pinned.

Why, or good to know: passlib 1.7.4 reaches into bcrypt in a way that changed in bcrypt 4.1, so on a clean install every password hash failed. The running server had 3.2.2, so nobody knew.
