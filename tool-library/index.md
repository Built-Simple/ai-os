# Tool library: index

Every tool we tried, with the verdict and the lesson. See [README.md](README.md) for how to read a verdict.

| Tool | Kind | Verdict | Date tried | One-line lesson |
|---|---|---|---|---|
| [Blender](3d-and-cad/blender.md) | 3d-and-cad | KEEP | 2026-11-26 | The core renderer; pin the version because many scripts depend on its API. |
| [CadQuery and build123d](3d-and-cad/cadquery-build123d.md) | 3d-and-cad | KEEP | 2026-11-26 | Python-built parts and assemblies export STEP and STL cleanly. |
| [cascadio (STEP to GLB)](3d-and-cad/cascadio.md) | 3d-and-cad | KEEP | 2026-11-28 | STEP to GLB in 0.09 s keeping part hierarchy; fix the -90 degree rotation and units. |
| [FreeCAD](3d-and-cad/freecad.md) | 3d-and-cad | KEEP | 2026-11-26 | STEP to STL works headless; the --version flag crashes. |
| [Geometry Script (Blender add-on)](3d-and-cad/geometry-script.md) | 3d-and-cad | KEEP | 2026-11-28 | Typed Python for geometry nodes (about 15 lines for a growing tower); nightly pin; hide parts with selection, not zero scale. |
| [OpenSCAD](3d-and-cad/openscad.md) | 3d-and-cad | KEEP | 2026-11-26 | Script to STL works. |
| [Cartopy](animation-and-video/cartopy.md) | animation-and-video | KEEP | 2026-11-27 | Offline map and border animation on one CPU core; check coarse data at the final zoom. |
| [FILM (frame interpolation)](animation-and-video/film.md) | animation-and-video | KEEP | 2026-11-20 | Pairs with the video model to double frame rate. |
| [HunyuanVideo 1.5 (image-to-video, with text-to-video)](animation-and-video/hunyuanvideo.md) | animation-and-video | KEEP | 2026-11-20 | Kept a machine's shape better than Wan 2.2 in our 2026-11-20 480p run; text-to-video soft at 480p; uses a whole 24 GB card. |
| [HyperFrames + anime.js](animation-and-video/hyperframes.md) | animation-and-video | KEEP | 2026-11-28 | Fast deterministic kinetic text on the CPU; pre-seed fonts and turn off browser GPU. |
| [ThorVG (+ thorvg.cli-tools)](animation-and-video/thorvg.md) | animation-and-video | KEEP | 2026-11-28 | Templated Lottie overlays render on the CPU in seconds; MP4 needs a small C++ pipe to ffmpeg. |
| [cloudflared](cli-agents/cloudflared.md) | cli-agents | KEEP | 2026-11-26 | Tunnel client; ran fine. |
| [GitHub CLI (gh)](cli-agents/gh.md) | cli-agents | KEEP | 2026-11-26 | Works; watch for a broken apt signature that blocks updates. |
| [jq](cli-agents/jq.md) | cli-agents | KEEP | 2026-11-26 | JSON in scripts. |
| [psql (PostgreSQL client)](cli-agents/psql.md) | cli-agents | KEEP | 2026-11-26 | Standard Postgres client. |
| [rclone](cli-agents/rclone.md) | cli-agents | KEEP | 2026-11-26 | Good for Drive sync; use your own Google client id for big jobs. |
| [restic](cli-agents/restic.md) | cli-agents | KEEP | 2026-11-26 | Init, backup, snapshot and restore all passed. |
| [sqlite3](cli-agents/sqlite3.md) | cli-agents | KEEP | 2026-11-26 | Local ledgers and queues with no server. |
| [Stripe CLI](cli-agents/stripe-cli.md) | cli-agents | KEEP | 2026-11-26 | Use the key through a secret runner; no login needed. |
| [wrangler](cli-agents/wrangler.md) | cli-agents | KEEP | 2026-11-26 | 4.168.0 runs via npx (2026-11-26); pass the token through a secret runner. |
| [Demucs](creative/demucs.md) | creative | KEEP | 2026-11-26 | Four stems from a 5 s clip in 8.8 s on the CPU. |
| [exiftool](creative/exiftool.md) | creative | KEEP | 2026-11-26 | Strip location metadata before you post. |
| [ffmpeg](creative/ffmpeg.md) | creative | KEEP | 2026-11-26 | The glue for every encode, cut and caption burn. |
| [Manim Community](creative/manim.md) | creative | KEEP | 2026-11-26 | Explainer animation works; no LaTeX, so use Text. |
| [MLT (melt)](creative/mlt-melt.md) | creative | KEEP | 2026-11-26 | Joins clips from the command line. |
| [SoX](creative/sox.md) | creative | KEEP | 2026-11-26 | Safe, simple audio edits. |
| [whisper (speech to text)](creative/whisper.md) | creative | KEEP | 2026-11-26 | Transcripts and caption timing; put it in its own venv. |
| [gifski](image/gifski.md) | image | KEEP | 2026-11-26 | Good GIFs from frames; install from the release binary. |
| [ImageMagick](image/imagemagick.md) | image | KEEP | 2026-11-26 | Scripted slides and contact sheets work. |
| [Inkscape](image/inkscape.md) | image | KEEP | 2026-11-26 | Headless SVG to PNG works; ignore the harmless warning. |
| [potrace](image/potrace.md) | image | KEEP | 2026-11-26 | Bitmap to vector from the command line. |
| [Qwen-Image-Edit 2511 + Lightning 4-step LoRA](image/qwen-image-edit-2511.md) | image | KEEP | 2026-11-20 | 18 s per image with Lightning; keeps the subject faithful; garbles sign lettering. |
| [rembg](image/rembg.md) | image | KEEP | 2026-11-26 | One clean cut-out in a smoke test, ~22 s on CPU. |
| [InfiniteTalk](animation-and-video/infinitetalk.md) | animation-and-video | MAYBE | 2026-11-20 | Works, but 372 s of GPU for 5 s of video; only worth it for a mascot. |
| [Practical-RIFE (frame interpolation)](animation-and-video/practical-rife.md) | animation-and-video | MAYBE | 2026-11-27 | Halves the frames you render (194 of 390 in our test; interpolation ~8 s GPU; a full render not timed against it); fine on slow spans; breaks on fast blades, lighting changes and thin parts, so it needs a span map and a similarity guard. |
| [SeedVR2 3B (upscaling)](animation-and-video/seedvr2.md) | animation-and-video | MAYBE | 2026-11-20 | Tested once on a clean 3D render: faithful, little sharper; untested on AI or camera footage. |
| [doctl (DigitalOcean CLI)](cli-agents/doctl.md) | cli-agents | MAYBE | 2026-11-26 | Installed; token pending, so not yet proven. |
| [Google Cloud CLI (gcloud)](cli-agents/gcloud.md) | cli-agents | MAYBE | 2026-11-26 | Installed; sign-in still pending, so not yet proven. |
| [himalaya (email CLI)](cli-agents/himalaya.md) | cli-agents | MAYBE | 2026-11-26 | Installed; mailbox login pending, so not yet proven. |
| [MusicGen (musicgen-small)](creative/musicgen.md) | creative | MAYBE | 2026-11-26 | Works, but the weights are non-commercial: internal tests only. |
| [Wan 2.2 (image-to-video)](animation-and-video/wan-2-2.md) | animation-and-video | DROPPED | 2026-11-20 | Morphs the subject's geometry by the last frame. |
| [Qwen-Image-Edit 2509](image/qwen-image-edit-2509.md) | image | DROPPED | 2026-11-20 | Smaller, smoothed subject than 2511; dropped. |
| [Qwen-Image-Layered](image/qwen-image-layered.md) | image | DROPPED | 2026-11-20 | Tried 2026-11-20, not adopted; we didn't record what we tested, so no judgement of quality; weights ~20 GB. |
| [Stable Audio Open 1.0](creative/stable-audio.md) | creative | NOT TRIED YET | 2026-11-26 | Installed but never run: gated weights and a licence registration come first. |
| [Papercraft skill](other/papercraft.md) | other | NOT TRIED YET | 2026-11-28 | Not tried yet: still being vetted. |

Count: 45 tools. KEEP 33, MAYBE 7, DROPPED 3, NOT TRIED YET 2.
