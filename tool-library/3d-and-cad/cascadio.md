# cascadio (STEP to GLB)

- **Verdict: KEEP**
- **Kind:** 3d-and-cad
- **Date we tried it:** 2026-11-28
- **Home page:** not recorded in our files; search the project's name.
- **Licence:** MIT; it bundles OCCT (LGPL-2.1 with exception), per our research note.

## What it does

Converts CAD STEP files to GLB (a 3D format Blender imports), keeping part names, colours and assembly nesting.

## What we learned

- Tried: built a 17-part bench vise in code (3 sub-assemblies), exported one STEP, converted it with cascadio 0.1.1 in a subprocess. It took 0.09 s, 107 MB of memory and made a 549 KB GLB. All 17 parts, the 3 assembly names and the nesting arrived as separate nodes, and colours arrived as materials.
- Imported into Blender and rendered an 8 s vertical clip: a 6 s turntable plus a 2 s exploded pull-apart done by moving the part groups.
- STEP to GLB is fast and runs on the CPU. Keeping the hierarchy makes exploded views a few lines of code.
- Gotchas: the importer lays a Z-up CAD model on its back, so rotate the root -90 degrees about X; units arrive in metres; a flat STEP (no assembly structure) stays flat, so the customer's file decides whether an explode is possible; STEP colours survive but the look needs a metal material override.
- Run converters in a subprocess with a time limit and a memory limit, because the input file is untrusted.
- Limits of our test: only a model we built ourselves. No customer STEP, no IGES, no test of curved-surface quality.

## Sample output

Sample: 2026-11-28: an 8 s clip of a bench vise turning, then pulling apart into its parts. Internal clip, not published.

If you try it, tell us what you made: open an issue.
