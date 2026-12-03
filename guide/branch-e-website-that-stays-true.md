# Branch E: A website that stays true

For anyone with a business website, or who wants one, and wants it to stay right without checking it every day. At the end your site is built from your real material, every change is staged, checked on the live site and can be undone in one step, and its forms and facts are tested rather than assumed.

Needs first: the whole trunk (0.1 to 4.4). It relies most on parts 2 and 3: your repo holds the site, and your vault holds the key to your hosting.

**If you only read one thing:** a change to a live site is staged, checked on the live page, and can be undone in one step, and every fact on the site carries its source and its date.

These lessons have no `tools/guide` check: they are principles and practice you read and do with your agent. Each one names a test you can look at instead.

## E1 Build it from a reference

Gather the real material first, then build the whole site from it in one go. Short, plain copy, and let your work do the selling.

**You:** 1 step. Put your material in one folder: photos of your work, the services and prices you actually offer, your hours and area, your logo, and any customer quotes you have permission to use.

**Your agent:** Lists what is missing before it builds anything, and asks once for all of it, not one item at a time. Then it builds the site from that folder: a headline, one line per service, how to reach you, and the photos. No filler paragraphs and no marketing phrases you would not say out loud. Every claim on the site comes from something in the folder, and the agent keeps a short list of which file each one came from.

**How you know it works:** Pick any sentence on the site and ask your agent where it came from. It points to a file in your folder. If it can't, that sentence goes.

**What we learned:** In November 2026 a site we built for a client never went live. We had written it in our own words while waiting for the client's photos and details, the material never came, and a site without the real work in it had nothing to launch. Since then the rule is material first, then build. A site made from someone's real photos and real prices goes live faster and reads like them, not like a template.

## E2 Stage, check, deploy, roll back

Every change goes to a preview first, is checked on the live site after it ships, and can be undone in one step. A release that rolled back for a reason nobody knows is not "fine" until someone knows the reason.

**You:** 1 step. Tell your agent the three things the live site must always show (for example: your phone number, the contact form, the opening hours).

**Your agent:** Before each deploy it records a rollback point: the exact version that is live now. It builds the change to a preview address and checks it there. It deploys, then checks the live site itself, not the preview: each page loads, your three things are present, and it looks right at phone width. If a live check fails, it puts the recorded version back without waiting, and writes one line saying what failed. When a release rolls back, it does not call a later passing run "fixed": it says the cause is unknown until it finds it.

**How you know it works:** Do a fire drill, first on a preview or test page, never on your real site on day one. Ask your agent to ship a change to that test page that makes one of your three checks fail. The check fails, the page is back to the old version within minutes, and you get one line saying so. Only after one preview drill has passed, run it once on the live site with a harmless forced failure that hides nothing real.

**What we learned:** In December 2026 a daily rebuild of one of our sites failed its live check and rolled back by itself, and a re-run of the same build passed. The automatic rollback did its job. The lesson is the second half: a pass after a failure tells you the site is right now, not that the problem has gone. Until someone knows why the first run failed, it is written down as "cause unknown", not "fixed".

## E3 Corrections that search engines notice

A fix isn't finished when the page changes. It is finished when search engines have been told, and only about pages whose content really changed.

**You:** 1 step. Add your site to Google Search Console and Bing Webmaster Tools (both free), signed in with the business account, not your personal one.

**Your agent:** Keeps a sitemap (a file listing your pages and when each last changed, which search engines read) whose dates change only when a page's content changes. After a correction it updates that date and notifies the search engines that accept change notices (IndexNow, a free way to tell some search engines a page changed, is one; check its current list). Google reads your sitemap, so the agent re-submits it in Search Console. When traffic drops, it checks Search Console first for manual actions and security problems before changing anything. Then it changes one thing at a time, and writes down beforehand which numbers on which day will count as working and which as wrong.

**How you know it works:** Correct one fact on a page. Within a day your agent shows you the new sitemap date for that page only, and the notice it sent.

**What we learned:** In December 2026 our first run of change notices told search engines that dozens of pages had changed when only their dates had. A notice should mean the content changed, or it teaches the search engine to ignore you. When traffic falls, change one thing at a time, and write down the numbers that will judge it before the change, so nobody can move them afterwards to make a result look better.

## E4 Forms, analytics and privacy

A form isn't working until a real test message has arrived where someone reads it. Collect the least you need, and publish only the folder that is meant to be public.

**You:** 1 step. Fill in your own contact form from your phone, with "TEST" in the message.

**Your agent:** Follows your test message from the form to the inbox or list where it lands, and checks that a person would actually see it. It checks that only the site's public folder is reachable: a request for the site's source files or its git folder gets "not found". If a login on the site depends on a password setting, it checks that the login refuses everyone when that setting is missing, rather than letting everyone in. It counts visits with privacy-friendly analytics on public pages only. It writes a short privacy note saying what the form collects, where it is kept and who can read it, and it never stores data that a source's terms forbid you to store.

**How you know it works:** Your TEST message is in front of you within the time your site promises, and your agent shows you that a request for your site's git folder returns "not found".

**What we learned:** In November 2026 we found a contact form on a site we look after that had thanked every visitor and sent their message nowhere, for a long time. Nobody had ever sent a test message through it. A form's thank-you page proves only that the button works.

## E5 Local directories from public records: a case study

If you publish facts about other people's businesses, publish only facts, each with its source and its date, never opinions. Read this one even if you never build a directory: the rules apply to any page about someone else.

**You:** 0 steps. This lesson is a story to read.

**Your agent:** Reads it with you and turns the rules that fit your site into lines in your `CLAUDE.md`.

We built a directory of local trade businesses from public records: licence lists, and what each business's own website says. What held up:

- **Facts, not verdicts.** Each line is a sourced, dated fact ("as of" a date). An early version had AI-written judgments of named businesses; a review in November 2026 found them and they were ruled out. Words about a named business are a legal and reputational risk.
- **Never describe a non-event as a refusal.** Pages said some sites "block automated checks" when we had never asked them. Turn a rule like this into a check: a page may say someone refused only when a recorded refusal stands behind it.
- **Check identity before you publish.** In November 2026 many entries were reading another business's site, or a parked domain, as the business's own.
- **Removal:** a page nobody has claimed comes down at once on request; a claimed page is the claimant's to decide; a legal letter takes it down at once.
- **Publishing never depends on a reply, a fix or a payment.**

**How you know it works:** Pick any line on such a page. Its source and date are on the page, and the source still says the same.

**What we learned:** In its best weeks, in late November 2026, the site drew very few clicks for the searches it appeared in, and then it fell out of Google. Being correct is necessary, and it was not enough to stay visible.
