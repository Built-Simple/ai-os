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

## Make sound effects with a local model

**Didn't work** (2026-10). Tool: AudioGen. Cost: free program.

It would not install.

Why: reason not recorded.

## Make short vertical clips by rendering a 3D scene from a script, with no AI video

**Partly worked** (2026-10). Tool: Blender. Cost: free program.

The second test clip was good enough to set the bar: one object, glass, rim light, shallow focus, a slow push-in. Not finished: it still needed an HDRI light, a real material, glare that does not wash out the subject, and sound.

Why, or good to know: Render to numbered pictures and join them after; one bad frame in a straight-to-video render wastes the whole run.

## Give old photos a gentle 3D movement

**Worked** (2026-10). Tool: Depth Anything V2 Small. Cost: free (Apache 2.0).

It runs on an ordinary processor, once per photo, and looks good on archive pictures.

Why, or good to know: The near part moves as usual and the far part lags a little, so faces and buildings do not bend.
