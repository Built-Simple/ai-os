# Give an agent new skills

Things we tried and what happened. [All groups](README.md)

## Use two design skill sets to make a three-second title card

**Worked** (2026-11). Tool: design-dna and Genjutsu for Claude Code, headless Chromium, FFmpeg. Cost: free.

A measuring script took an 8-colour palette from our own frames, the type and movement rules came from the other set, and 60 frames were rendered to a clip on the first try.

Why, or good to know: The colour check compares with the whole picture and reported a large difference on a title card, so it helps only with the same kind of picture. An earlier reading had said skip, because it believed the computer had no browser. We read the files first, kept to fixed versions and left out the part that starts many agents.

## Add a second command-line way to reach Gemini, named in a research note

**Didn't work** (2026-11). Tool: npm package gemini-api; Gemini API with a free key. Cost: free tier.

The package with that name is a client for the Gemini cryptocurrency exchange, published by an individual, and not a Google program. The task was written from the note, and could not be done as written. Asking Google's address directly with the key did work, in about 28 seconds the first time and 13 the next.

Why, or good to know: An agent's research note gave a real-sounding name. Look at who publishes a package before installing it. The first calls came back with error 503, too busy.

## Add ready-made skill files to a coding agent after checking them

**Partly worked** (2026-10). Tool: Three.js skills (CloudAI-X/threejs-skills) for Claude Code. Cost: free.

The audit was clean: text files only, nothing that runs. The check against the official migration guide found old advice in them (uv2 for uv1, PostProcessing for RenderPipeline, RGBELoader for HDRLoader). The agent was refused when it tried to copy them into place, and stopped there. With the owner's approval they were put in the same day.

Why, or good to know: The skills said they were checked against r160 and up; three.js was at r187.

## Add animation skill files to a coding agent after reading them

**Worked** (2026-10). Tool: GSAP and LottieFiles motion-design skills for Claude Code. Cost: free.

Read file by file: text only, nothing that runs, nothing fetched. Copied by hand; the install command in the README was not run. Whether the animation got better was not measured.

Why: reason not recorded.
