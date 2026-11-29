# Cartopy

- **Verdict: KEEP**
- **Kind:** animation-and-video
- **Date we tried it:** 2026-11-27
- **Home page:** not recorded in our files; search the project's name.
- **Licence:** Code BSD-3; the Natural Earth map data it uses is public domain (as recorded in our trial note).

## What it does

Draws maps and map animations from Python. We used it to draw country borders and zoom between views, frame by frame, then joined the frames with ffmpeg.

## What we learned

- Tried: a 13 s vertical 1080x1920 30 fps border morph. The view zooms from all of Europe to one lake, and three countries' land borders draw themselves in. Dark ink on parchment land and pale-blue water, a red head dot, no text.
- Why we kept it: 390 frames in about 7 minutes on one CPU core, no GPU, and it runs fully offline from pre-seeded Natural Earth 10m data. No map service and no cost.
- Map borders and zooms can be made fully offline on one CPU core from pre-seeded map data, so a map API is not needed.
- Natural Earth 10m data is coarse at lake or town zoom. Check the final zoom frame and bring finer data for close-ups.
- Tune land and sea tints per scene: the defaults made a country and the sea the same tone at the start.
- Install notes: a plain Python venv with pinned versions (cartopy 0.26.0, matplotlib, numpy, shapely), a pre-seeded data folder, run in isolated mode, then ffmpeg (libx264, crf 18) to encode.

## Sample output

Sample: 2026-11-27: the 13 s border-morph clip described above. It stayed on our side and was not published.

If you try it, tell us what you made: open an issue.
