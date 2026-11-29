# HyperFrames + anime.js

- **Verdict: KEEP**
- **Kind:** animation-and-video
- **Date we tried it:** 2026-11-28
- **Home:** github.com/heygen-com/hyperframes (as recorded in our notes; version 0.9.101, anime.js 4.5.0).
- **Licence:** HyperFrames: Apache-2.0 (from our research note). anime.js: MIT. Check each project's own page before relying on this.

## What it does

Renders HTML and JavaScript animation to video, frame by frame, through a headless browser. We paired it with anime.js to make kinetic text cards.

## What we learned

- Tried: a 15 s vertical 1080x1920 30 fps kinetic title card. Words snap on at set beats over a dark studio look with one orange accent, with a click-and-whoosh sound bed. 450 frames in about 12 s on the CPU, and the output is deterministic.
- Why we kept it: fast, deterministic, and anime.js drove it with no GSAP. Good for kinetic text, title cards and receipts.
- Pre-seed fonts locally. It fetched a web font at render time, which is a network call and breaks offline runs.
- Pass the flag that turns off browser GPU use (--no-browser-gpu), or the browser takes a graphics card.
- Its linter reports a missing window.__timelines for anime.js-only compositions, although the render works. Add a stub timeline or ignore the error.
- Text must sit clear of the area the platform covers (the bottom of a vertical short) and not be placed over the subject.

## Sample output

Sample: 2026-11-28: a 15 s title card with three snapping words and sound. Internal clip, not published.

If you try it, tell us what you made: open an issue.
