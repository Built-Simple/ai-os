# Check work before it goes out

Things we tried and what happened. [All groups](README.md)

## Find parts that overlap in a 3D model before rendering it

**Partly worked** (2026-11). Tool: Blender, a script of ours. Cost: free program.

The old check passed models that a person could see were wrong. The strict one found 508 overlaps in one model of 862 parts. A render is now refused until someone has looked at close-up pictures of the finished model and said so.

Why, or good to know: The old one allowed pairs by wildcard, called every contact under 2 cm a fit, looked at one pose only, and compared nothing with real sizes.

## Prove that a Python web app installs and passes its tests on a clean machine

**Worked** (2026-09). Tool: GitHub Actions, pytest; passlib 1.7.4, bcrypt 3.2.2. Cost: not recorded.

The tests went green, and the clean install showed what the running server had hidden: five packages missing from the requirements, and bcrypt not pinned.

Why, or good to know: passlib 1.7.4 reaches into bcrypt in a way that changed in bcrypt 4.1, so on a clean install every password hash failed. The running server had 3.2.2, so nobody knew.
