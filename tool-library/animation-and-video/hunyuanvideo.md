# HunyuanVideo 1.5 (image-to-video, with text-to-video)

- **Verdict: KEEP**
- **Kind:** animation-and-video
- **Date we tried it:** 2026-11-20
- **Home page:** not recorded in our files; search the project's name.
- **Licence:** check the project's own page.

## What it does

Open-weights video generation. Image-to-video turns one still into a short clip; text-to-video makes a clip from a prompt.

## What we learned

- Tried 2026-11-20 on our own GPUs. 480p image-to-video took 214 s and kept the engine's shape. We pair it with FILM interpolation (see film.md).
- Vertical 9:16 text-to-video took 476 s and was soft at 480p, so we treat it as low-priority B-roll.
- It fills the whole card (24.2 GB peak), so nothing else can share the GPU with it.

## Sample output

sample: none on file

If you try it, tell us what you made: open an issue.
