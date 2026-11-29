# ThorVG (+ thorvg.cli-tools)

- **Verdict: KEEP**
- **Kind:** animation-and-video
- **Date we tried it:** 2026-11-28
- **Home:** github.com/thorvg/thorvg and github.com/thorvg/thorvg.cli-tools (v1.1.4, as recorded in our notes).
- **Licence:** MIT (the Python binding is a separate third-party project with a different licence).

## What it does

A small vector-animation renderer for SVG and Lottie files. We used it to make overlays (lower thirds, stamps) from plain JSON and composite them over an existing video.

## What we learned

- Tried: two hand-written Lottie files (a lower third that fades and rises, and a stamp that slams in with a shock ring) rendered by a 40-line C++ loop to raw frames and composited over a 10 s vertical clip with ffmpeg. 300 frames rendered in seconds on the CPU. Our overlap check passed: the overlay covered none of the subject and stayed inside the safe area.
- Why we kept it (as a thin overlay adapter): text, shapes and easing all work from plain JSON, so overlays can be templated from Python.
- The command-line tools only make GIF and PNG. For MP4 you need a small C++ loop that pipes RGBA frames to ffmpeg.
- Text needs the font (ttf) loader built into the engine.
- Overlays still need the overlap check, with timings that dodge the subject's motion. Time them around the build, not at a fixed position.

## Sample output

Sample: 2026-11-28: a 10 s clip with a lower third and a stamp over an existing machine-teardown short, plus the overlay alone with transparency. Internal clip, not published.

If you try it, tell us what you made: open an issue.
