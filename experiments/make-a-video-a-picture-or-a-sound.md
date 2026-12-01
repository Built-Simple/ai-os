# Make a video, a picture or a sound

Things we tried and what happened. [All groups](README.md)

## Try music made by a local model, and read what its licences say

**Partly worked** (2026-11). Tool: MusicGen small. Cost: free.

It works: five seconds of music took 91 seconds on an ordinary processor.

Why, or good to know: The code is MIT; the weights are CC BY-NC 4.0, which does not allow commercial use. audiocraft would not install on Python 3.11, so it runs through transformers.

## Run a video channel on AI-generated clips

**Didn't work** (2026-11). Tool: AI image and video models, a synthetic voice, YouTube. Cost: not recorded.

As of 24 November, nine episodes of about 100 seconds had a median of 110 views after two days and 43.6% watched. Production was paused the next day.

Why, or good to know: The owner judged that the disconnected AI clips weren't working. What was tried next was scenes built in code.

## Find the length that gets short 3D-build videos watched

**Partly worked** (2026-11). Tool: YouTube Shorts. Cost: free.

15 seconds or less: 15 videos, median 1,310 views, 98% watched. 31 to 60 seconds: 4 videos, median 13.5 views, 34% watched. The long ones were paused.

Why, or good to know: Small numbers, different subjects, no controlled test. 16 to 30 seconds had only two videos, so it says nothing.

## Turn still pictures into moving shots for four short story videos on your own card

**Worked** (2026-10). Tool: Z-Image and Wan 2.2. Cost: free models.

Four videos of 94 to 100 seconds came out and passed our script's checks. Two shots stayed as still pictures because their retries failed, and one was cut because its picture contradicted the words.

Why, or good to know: With the words "miniature diorama" in the request, hands and props walked into 7 of one video's first 16 clips. Leaving the phrase out, and naming hands and intruding objects as unwanted, fixed all 7. Z-Image takes no list of unwanted things, so say what should be there.

## Run an overnight batch of pictures and moving shots on two graphics cards

**Partly worked** (2026-10). Tool: Z-Image, LTX-Video and Wan 2.2, two RTX 3090. Cost: free models.

437 items came out and 4 failed. All four failures were Wan 2.2 running out of memory.

Why, or good to know: The batch had only two Wan clips, and a failed first try and a failed second try each count, so most likely both clips failed twice. Our notes point to the step that turns the result into a picture. That is from the code and public reports: the error text itself was not read.

## Render a short 3D cutaway with no graphics card

**Worked** (2026-10). Tool: three.js in headless Chromium, its software renderer, and FFmpeg. Cost: free programs.

An 18-second clip of 540 frames at 1080x1920 took 177 seconds, about 0.33 seconds a frame. A later version with soft shadows and blur took about 1.1 seconds a frame. Our notes say two runs give the same bytes.

Why, or good to know: Every frame is worked out from its number alone, so it can be made again exactly. The versions of three.js and of the browser are fixed, and nothing loads from the web.

## Render a few frames with Blender on the processor

**Partly worked** (2026-10). Tool: Blender, 540x960, 48 samples, 48 frames. Cost: free.

About 3.2 seconds a frame. It looked clean but plain. The graphics card did not start (OptiX error 7804).

Why, or good to know: One test scene. A slow but sure way to begin. Our notes of that day don't say what the error came from.

## Move the voice of short videos from an online service to your own computer, and check every line

**Worked** (2026-10). Tool: Kokoro for the voice, faster-whisper to listen to it. Cost: free models.

The online voice (edge-tts) had stopped working after five videos. Now each line is written down by a second model and said again until it matches the script. On four later videos of another series the match was 0.978 to 0.989.

Why, or good to know: The same check measures speed: the earlier videos ran at 167 to 219 words a minute, and the first with the new voice at 146. Its score did not go up with it. Our notes don't say why the online voice stopped.

## Make sound effects with a local model

**Didn't work** (2026-10). Tool: AudioGen. Cost: free program.

It would not install.

Why: reason not recorded.

## Make short vertical clips by rendering a 3D scene from a script, with no AI video

**Partly worked** (2026-10). Tool: Blender. Cost: free program.

The second test clip was good enough to set the bar: one object, glass, rim light, shallow focus, a slow push-in. Not finished: it still needed an HDRI light, a real material, glare that does not wash out the subject, and sound.

Why, or good to know: Render to numbered pictures and join them after; one bad frame in a straight-to-video render wastes the whole run.

## Make a picture and a short video from a command-line agent with no extra payment

**Didn't work** (2026-10). Tool: Antigravity CLI (agy), gemini-3.8-flash. Cost: nothing spent.

Neither came out. Asked for a picture, it answered with a description of one. It had no command for video, so that was not tried.

Why, or good to know: A subscription in the web app and the paid interface for programs are separate things: check which one a tool can use before planning on it. The agent wrote this report about itself, and the prices and limits in it came from web pages we did not check.

## Have a chat agent make three short video clips

**Didn't work** (2026-10). Tool: Grok Imagine, asked for by an agent session. Cost: nothing used.

0 of 3. The session had a tool for still pictures and none for video, and the website asked for a sign-in, so nothing was started.

Why, or good to know: What the website can do is not always what the agent on the same plan can do: ask it for one clip before planning three. This is the agent's own report.

## Give old photos a gentle 3D movement

**Worked** (2026-10). Tool: Depth Anything V2 Small. Cost: free (Apache 2.0).

It runs on an ordinary processor, once per photo, and looks good on archive pictures.

Why, or good to know: The near part moves as usual and the far part lags a little, so faces and buildings do not bend.
