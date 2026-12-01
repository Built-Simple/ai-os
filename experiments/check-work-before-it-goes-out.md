# Check work before it goes out

Things we tried and what happened. [All groups](README.md)

## Try a model as the fact checker on three drafts

**Worked** (2026-11). Tool: Gemini, a script of ours. Cost: not recorded.

It passed a true draft, failed one with a wrong number planted in it, and failed a claim with no source, in half a minute to three minutes each.

Why, or good to know: Three live checks, on our own pages only. 32 tests pass. It was not in daily use yet.

## Find parts that overlap in a 3D model before rendering it

**Partly worked** (2026-11). Tool: Blender, a script of ours. Cost: free program.

The old check passed models that a person could see were wrong. The strict one found 508 overlaps in one model of 862 parts. A render is now refused until someone has looked at close-up pictures of the finished model and said so.

Why, or good to know: The old one allowed pairs by wildcard, called every contact under 2 cm a fit, looked at one pose only, and compared nothing with real sizes.

## Try a deploy checklist that a program enforces, on an old change

**Partly worked** (2026-10). Tool: A script of ours and Gemini as the reviewer. Cost: not recorded.

The checklist said no, as it should: four of its five points could not be shown. The reviewing model said PASS and in the same line described a bug it had found.

Why, or good to know: A verdict and its reason can contradict each other, so read both. The reviewer had also been given only part of the change, because the worker could not save the whole of it.

## Prove that a Python web app installs and passes its tests on a clean machine

**Worked** (2026-09). Tool: GitHub Actions, pytest; passlib 1.7.4, bcrypt 3.2.2. Cost: not recorded.

The tests went green, and the clean install showed what the running server had hidden: five packages missing from the requirements, and bcrypt not pinned.

Why, or good to know: passlib 1.7.4 reaches into bcrypt in a way that changed in bcrypt 4.1, so on a clean install every password hash failed. The running server had 3.2.2, so nobody knew.
