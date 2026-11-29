# Geometry Script (Blender add-on)

- **Verdict: KEEP**
- **Kind:** 3d-and-cad
- **Date we tried it:** 2026-11-28
- **Home:** GitHub account carson-katri, project 'Geometry Script' (exact address not recorded in our files).
- **Licence:** Add-on code GPL-3.0; the renders you make with it are yours.

## What it does

Lets you write Blender geometry-node graphs as typed Python instead of wiring nodes by hand.

## What we learned

- Tried: a nightly build for Blender 5.2, verified by checksum and unpacked into a copy of the Blender config. One typed tree with one keyframed input builds an 11-floor tower bottom to top (each slab, then its columns, roof last). 7 s vertical CPU preview, 12 samples.
- Why we kept it: it loaded on Blender 5.2.2 with no errors and the typed calls worked first time. Growth logic is about 15 readable lines instead of a hand-wired graph, and it animates from one keyed value. Suits procedural 'grows floor by floor' builds.
- Caveats: it is a nightly add-on pinned to Blender 5.2 (below 5.3) by checksum. Install it into a copied config, never the shared one.
- In Blender 5, layered actions need channelbags for LINEAR keys.
- Zero-scale instances render black, so hide parts with a selection field instead.
- It was a trial, not a finished build, so we did not add the result to our asset library.

## Sample output

Sample: 2026-11-28: a 7 s preview of an 11-floor tower growing floor by floor. Internal clip, not published.

If you try it, tell us what you made: open an issue.
