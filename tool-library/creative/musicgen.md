# MusicGen (musicgen-small)

- **Verdict: MAYBE**
- **Kind:** creative
- **Date we tried it:** 2026-11-26
- **Home page:** not recorded in our files; search the project's name.
- **Licence:** Code MIT, but the weights are CC-BY-NC 4.0 (checked 2026-11-26): not OK in posts, ads, client work or anything monetized.

## What it does

Generates music from a text prompt.

## What we learned

- Smoke test 2026-11-26: a 4.94 s clip in about 91 s on the CPU, run through the Hugging Face transformers library rather than audiocraft, because audiocraft pinned a version of av that has no wheel for Python 3.11.
- Verdict MAYBE: it works, but the non-commercial weights make it internal testing only. We made the wrapper print that warning on every run.

## Sample output

sample: none on file

If you try it, tell us what you made: open an issue.
