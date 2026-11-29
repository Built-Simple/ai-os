# Practical-RIFE (frame interpolation)

- **Verdict: MAYBE**
- **Kind:** animation-and-video
- **Date we tried it:** 2026-11-27
- **Home page:** not recorded in our files; search the project's name.
- **Licence:** check the project's own page.

## What it does

AI frame interpolation: render every second frame and let the model invent the frames in between, which halves the frames you render (194 of 390 in our test); interpolation took about 8 s of GPU time, and we didn't time a full render against it.

## What we learned

- Tried: v4.26 model, 2x. We rendered every second frame (194 of 390) and interpolated the rest, then compared with the full render on four kinds of motion. About 8 s of GPU for all 194 frames. Similarity scores (SSIM mean / min): jet teardown 0.982 / 0.908; typewriter 0.991 / 0.883; wheels 0.980 / 0.963; watch 0.981 / 0.942.
- Verdict, MAYBE: keep it for slow spans only. It is invisible on smooth camera moves and slow mechanisms (a watch, wheels).
- It fails on fast repeated parts (compressor blades ghost and double), on lighting changes and hard cuts (a key light is morphed to the wrong place), and on thin flat parts in fast motion (paper and typebars warp into waves).
- Never use it on a whole video. Render full frames for fast or lighting-change spans and interpolate only the slow spans between them.
- To adopt it you need a span map (which frames are full-render, which are interpolated) plus a per-frame guard: if the similarity of the two real neighbouring frames is below about 0.95, render that frame instead.
- Best fit: long 16:9 tours, where most spans are slow camera moves.

## Sample output

Sample: 2026-11-27: a side-by-side comparison of interpolated and fully rendered frames, with a metrics table and crops of the worst frames. Internal comparison only.

If you try it, tell us what you made: open an issue.
