# Branch B: The render pipeline: build, don't generate

For someone who wants short videos of real machines going together part by part, made in Blender by their agent, with no camera and no film crew. At the end you'll have one finished build video you have looked at yourself, a habit of checks that catch what scripts miss, and the build kept so you can use it again.

Needs first: the whole trunk (0.1 to 4.4), and part 5. It relies most on part 4. An NVIDIA graphics card, or a rented one by the hour (the rented route is designed but we have not run it for a reader yet).

**If you only read one thing:** every part on screen is something the code built from real measurements, and nothing goes out until a person who did not make it has looked at the real frames. Scripts check the numbers; eyes check the picture.

These lessons have no `tools/guide` check yet. The checking scripts we use are not in this template; each lesson says what to look at instead. B1 to B3 you can do on day one. Each later lesson is marked: either it comes after B1 to B3, or your agent builds a small tool for it first.

## B1 What it makes, and what it can't

Your agent can write a Blender script that builds a machine part by part and renders it going together. It cannot turn a sentence into a finished film, and it cannot tell by itself whether the result looks right.

*Do today.*

**You:** 2 steps. Pick one machine you would like to see built, ideally one with published dimensions. Tell your agent whether you have an NVIDIA card or would rather rent one.

**Your agent:** checks your graphics card, tells you which lessons in this branch apply, and sets expectations from real timings: a still image takes seconds, a small build about an hour of graphics-card time, a big vehicle a few hours. Without a card it stops before anything that costs money and says so.

**How you know it works:** your agent shows you the name and memory of your card, read from the card's own driver, not guessed. If there is no driver, it tells you this branch needs the rented route.

**What we learned:** in November 2026 we tried filling the gap between two code-built shots with an AI video model. Fewer than our bar of clean tries came out, a cutaway melted, fan blades changed shape, and parts appeared that the build never placed. A video that says it was built in code cannot have parts no code built. Since then, generated pieces only add atmosphere (lesson B9). The principle: decide what your video claims, then make sure every frame can back it up.

## B2 Your first part, from code

Start with one part and three still pictures, not a video. A still takes seconds and shows most mistakes before you spend an hour rendering.

*Do today.*

**You:** 2 steps. Install Blender from blender.org. Open the first still and say in plain words what looks wrong: too dark, cut off, too far away.

**Your agent:** writes a Python script that builds one part (a gear, a bracket) from simple shapes, sets a camera and lights, and renders one still with Blender running in the background (`blender -b -P <script>`). It checks the render really used the graphics card, because Blender can quietly fall back to the processor. For any animation it renders numbered image files and joins them into a video afterwards with ffmpeg, never straight to a video file. It keeps one unit of measure for the whole scene.

**How you know it works:** the still exists and took seconds, not minutes. Minutes means the processor did the work, and your agent should say so before going further.

**What we learned:** on our first night of rendering, in October 2026, a long render went straight into one video file and was stopped part way. An unfinished video file does not play, so all of it was lost. Numbered images can be picked up where they stopped. Later, in November 2026, the first stills of an engine showed only a quarter of it because the camera was too close; we learned that at the cost of seconds, not hours. The principle: make the cheapest picture that can show you a mistake, and make work that can be resumed.

## B3 A machine from real, licensed parts

Build from published measurements you are allowed to use, at the level of real parts. Keep the machine's true shape, and leave its logo, badge and brand name off.

*Do today.*

**You:** 2 steps. Confirm the source your agent found and the licence it copied from the source's own page. Look at the side view of model against source and say if the shape looks off.

**Your agent:** records every source before using it: the address, the licence wording copied word for word from the owner's own page, who made it and the date. It does not use a listing site's tag as proof of a licence. It builds real parts in the order they really go together: big parts singly, small parts in natural groups (a run of bolts, a pair of ribs), never a few large chunks. It draws the model over the source's dimensions and checks each part against real-world sizes (a tyre, a steering wheel, a bolt head). Files get plain names, never a brand.

**How you know it works:** a side view with the source's measurements drawn on it, where every mark lines up, and a written licence line for each source.

**What we learned:** in November 2026 a truck we built passed every script and still had a hood about twice as long as it should be; the owner saw it in one look, because nothing compared it with a real truck. The same month a museum scan carried a public-domain tag on one site, while the museum's own page said the files were for non-commercial use only. In December 2026 a skeleton build went together in about a dozen big chunks and the owner said it was not what was hoped for: the owner wanted each bone. The principle: real measurements, a licence read at its source, and real parts.

## B4 Every part lands where you can see it

The camera goes to each part as it is placed, and something on screen is always moving. A still frame reads as broken, even to children.

*After B1 to B3.*

**You:** 1 step. Look at a sheet of close-up stills of the busiest moments before any long render, and tell your agent in one sentence what you saw.

**Your agent:** makes each part arrive in an order that could really be built, after the thing it fastens to. It moves the camera to the side of the machine where the work is happening, moves in on the part as it lands, holds, then pulls back. Between landings the camera or a part keeps moving. It checks that parts do not pass through each other on the way in, not only where they end up, and that the part being placed is big enough to read on a phone.

**How you know it works:** watch the draft at phone size. Each part should arrive on the side you are looking at, and you should never wonder whether the video has frozen.

**What we learned:** in November 2026 one of our build videos had the camera behind the machine while the front was being assembled. We wrote a rule that the camera faces the side being built. The next build broke the rule anyway, because nothing checked it. In December 2026 the owner played a long skeleton build for a group of children, and they asked straight away whether it was broken: the camera stayed in one place and nothing moved for stretches. The pacing was fine; the stillness was not. The principle: the viewer watches the part being placed, so the camera has to be there, and motion has to be constant.

## B5 Check the camera before you spend graphics-card time

A rule your agent is meant to follow is not a check. A script that measures the camera, and refuses the render when it fails, is.

*Your agent builds this first:* the camera check script, before your first long render.

**You:** 1 step. When the check fails, look at the frames it names and agree which parts the viewer must see.

**Your agent:** before rendering, it measures every landing on the processor, with no rendering at all. For each part it asks three questions: is the part arriving on the camera's side, is it hidden behind parts already placed, and is it big enough to read on a phone screen. It fails the build when too many landings fail, and when any landing the viewer must see fails. It ties the result to the exact build script, so a changed script needs a new pass, and it does not start the render without one.

**How you know it works:** your agent shows you the check script it wrote and one run where it refused a render, with the share of landings that failed.

**What we learned:** in November 2026, the first time we ran a camera check across our builds, about two out of three of the builds already approved or scheduled failed it. The scheduled ones were held and re-cut instead of going out. Some had looked fine to everyone. The principle: turn each rule into a check that can say no, and run it before the expensive step, not after.

## B6 Look at real frames, every one where it matters

Scripts can prove the geometry. Only frames show what the light, the floor, the edges and the text actually did. Look at them by eye, and do not take a script's word that it looked.

*After B1 to B3.*

**You:** 2 steps. Look at a sheet of frames from across the finished video, and at any frame flagged. Say what is wrong in plain words: a part floating, the floor showing, a white surface blown out.

**Your agent:** makes the sheet from the final file, the one that will be uploaded, not from a working folder. It gives every check image a new name, so an old copy is never shown by mistake. Where it matters (the opening, any text, anything fast), it steps through every single frame, not a sample. It checks for black, frozen and silent stretches. It treats its own report that something "passed" as a claim to verify, and shows you the frames.

**How you know it works:** you can name a frame number and your agent shows you that exact frame from the final file.

**What we learned:** in November 2026 a frame-by-frame look at one finished truck found 13 defects every script had passed, from a frame floating beside its stands to a cab too short. The same month a helicopter re-render took more than three hours and was rejected on sight, after over a hundred automatic tests had passed. In December 2026, stepping every frame of a finished clip found a title card covering falling parts for under a second; it was re-cut. A check that never looked at the picture cannot vouch for it. The principle: the frame is the product, so the frame gets looked at.

## B7 One heavy job per graphics card, and mind the heat

Send every rendering job through one queue that runs one job per card, waits when the machine is hot, and keeps going after the agent that asked for it has gone.

*Your agent builds this first:* the queue, before you run two renders on one card.

**You:** 2 steps. Say yes once when your agent asks to install the queue as a service. Check once, with your own eyes, that every fan in the case spins under load.

**Your agent:** submits jobs, not loose commands. It runs one job per card, and a job that needs the whole machine waits its turn. It holds new work while the processor or a card is too hot, and tells you if something has waited a long time. It renders in pieces that can be resumed, and stops a job within minutes when the first frames are far too slow, which means the card is not doing the work. A cancel stops the whole job, including anything it started. Driver updates happen by hand, not automatically.

**How you know it works:** your agent shows you the queue it built and its log from a test where two renders were sent at once on a one-card machine: the second waited, and the temperature stayed under the limit you set.

**What we learned:** in October 2026 our processor ran at its heat limit during renders because the case fans were plugged into a header nothing drove; a person found it by looking inside. The automatic driver update told in lesson 4.3 hit a render too. The same month several agents ran their own render loops; some renders never ran when an agent's session ended, and a stopped job left heavy work running that filled the machine's memory. The principle: one place decides what runs, one heavy job per card, and heat is a limit, not a warning.

## B8 Sound and the finish

Build the sound from the same list of events that moves the parts, then measure the finished file, not the mix. The file you approve is the only file that goes out.

*Your agent builds this first:* the loudness check and the approval fingerprint.

**You:** 2 steps. Listen once, with headphones, to the finished file. Approve that exact file; if anything changes after, even an end card, it is a new file and needs a new look.

**Your agent:** times each sound to the moment its part lands, so every click falls on its part. It measures loudness and peaks (the loudest instants) after the final encode (turning the edit into the file that is uploaded), because encoding can push peaks over a level that measured fine before. It checks sound and picture are the same length before joining them, and that the video is not mostly silence. It adds any end card before the checks, never after, and ties your approval to a fingerprint of the file.

**How you know it works:** your agent shows you the fingerprint it saved with your approval and the script that compares it before upload. Change one second of a test copy and run it: the answer should be "not approved".

**What we learned:** in November 2026 a truck's sound peaked above the safe level only after encoding, and small changes to the limiter (the setting that caps peaks) moved it in ways we could not predict; only measuring the final file each time was safe. The same month three finished videos were mostly silent and passed our loudness check, because an average loudness ignores silence and a few loud taps carried it. The principle: measure the thing you ship, at the end, every time.

## B9 Generated extras, text and faces

Let code make everything that is a fact: every part, count and label. Generated pieces only add atmosphere. Text never covers the thing being built, and every character gets a face of its own.

*After B1 to B3.*

**You:** 2 steps. Decide whether you want generated shots at all. If you use characters, look at their faces side by side before anything renders.

**Your agent:** makes grime, dust and haze from the scene itself first. Labels name real parts in the scene, so a label for a missing part fails. Any generated shot is short, carries no part landing, count or caption, and is logged with what made it. Captions sit in the part of the phone screen the app does not cover, and never over the machine in any frame. For characters it gives each one a different head shape, nose, eyes and brows; one person at two ages keeps the same features and gains age marks.

**How you know it works:** a frame sheet where no caption touches the subject, and a still of all characters together in which a stranger could tell them apart.

**What we learned:** in November 2026 a full-width caption band on a batch of our short videos sat over the render; they were pulled from the schedule and re-cut. The same month, a cartoon animal series made from AI images showed a different animal and a different bridge in almost every clip. In December 2026 the owner noticed two characters in a paper-style short shared nearly the same face, and said same, near-same or wrong faces are the easiest tell that AI made something. The principle: anything a viewer would read as fact, or as a person, must be made deliberately.

## B10 The publish gate: a fresh reader, and facts in pictures

Before anything goes public, someone who did not make it judges it, and facts shown in a picture are checked as hard as facts in words.

*Your agent builds this first:* the gate's fact check, tested on a planted error before you trust it.

**You:** 1 step. Answer each finished video with one of three words: post (post this exact file), fix (right direction; fix it and bring it back, it never posts) or no (drop it). Your no is final.

**Your agent:** sends the finished file to a fresh reader, another agent or a person that did not make it, who watches the real file and reports what is wrong. It checks every claim in the title, description, captions and on-screen labels, including numbers drawn in the picture, against its sources. It refuses words the video cannot back up, sources it may not use, any logo or brand, and a video too like the last few. It uploads privately with a set time and keeps any hold on until someone has looked.

**How you know it works:** plant one wrong fact and one covered part in a test video. The gate should stop it, and name both. A gate that passes a planted error is not a gate.

**What we learned:** the untrue first comment told in lesson C5 was stopped by this kind of gate. In November 2026 a fact checker of ours turned out to pass everything: planted errors passed, and most were marked clean. And a count of graphics cards written into descriptions by a template was wrong on three uploads, because the template guessed instead of reading the render's own record. The principle: the maker cannot be the last reader, and a picture makes claims too.

## B11 From idea to public, and keep what you built

One real build, told as stages, so you can plan your own: and once it is finished, keep it, because a finished build is an asset you can use again.

*After B1 to B3.*

**You:** 1 to 2 steps. Look at the finished render and say what is wrong. Later, say what you would like to make from your kept builds.

**Your agent:** works in this order: measured source and licence (B3), build and camera check on the processor (B4, B5), render (B7), finish (B8), a frame-by-frame look (B6), the publish gate (B10), and only then a date. After that it files the build in a library: the script that makes it, the finished model without lights or cameras, a few named camera positions, and one line in a catalogue saying what it is and its licence.

**How you know it works:** ask your agent for a new video from an old build (a different angle, a compilation). It should start from the library, not rebuild.

**What we learned:** our biggest build of November 2026, a pickup truck, scored full marks on our own quality score twice while its hood was the wrong length. A person's look found that, then a frame-by-frame look found more, and each fix showed the next problem. When the camera check arrived, it failed too, and its publish date was withdrawn along with two other big builds. Our mistake was giving a date before the last gate had passed. The same month the owner asked that every finished build be kept, since builds are slow to make and cheap to reuse. The principle: a date comes last, and nothing finished is thrown away.
