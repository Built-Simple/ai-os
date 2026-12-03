# Branch H: Files, photos and video

For anyone whose photos, videos and documents are spread across a phone, a laptop and a cloud drive. At the end your agent can copy big files safely, find what you've saved, and turn phone footage into rough clips, with proof at each step.

Needs first: the whole trunk (0.1 to 4.4). It relies most on lessons 2.1, 2.2 and 4.4.

**If you only read one thing:** "it said done" is not proof. A copy is verified when sizes and checksums (a file's fingerprint: same fingerprint, same file) match, and it becomes a backup only once you have restored from it.

These lessons have no `tools/guide` check: they are principles and practice you read and do with your agent. Each one names a test you can look at instead.

## H1 A drive for big files, with verified copies

Git is for text and a cloud drive is for everything big. Every copy is checked by checksum before the original is touched, and a backup counts only after one restore from it has been proven.

**You:** 2 steps.

1. Make your own Google OAuth client (a free key that lets your copy tool sign in to your Drive as you) in the Google Cloud console. Your agent gives you the clicks; it cannot sign in for you.
2. Approve the consent screen in your browser, once.

**Your agent:** follows `recipes/drive-for-big-files/`: one drive connection per role (read-only for agents that only read, write access for the one copy job), the folder layout (inbox, handoff, archive, backups) and `verified_copy.py`, which copies, compares checksums, and removes the local file only when the check passed and you asked for that. Unattended jobs use copy, never sync, because sync deletes on the far side. It leaves a small pointer in git: path, size, checksum, date. Once a month it restores one backup into a scratch folder and compares every file.

**How you know it works:** change one byte of a test file on the drive and run the copy again. It must report a failure and keep your local copy. Then ask for the last restore drill: a date, and "N files, 0 mismatched".

**What we learned:** our nightly memory backup became a backup only when a restore drill proved it (the story is in lesson 4.4). Before that it was a copy we hoped worked, and the drill is still done by hand, so schedule yours. In October 2026 a sync job also told us all was well because the newest file had arrived, while the sync had been stopped for almost two days. A test of files that arrived cannot see the files that didn't: check a time stamp the job writes after each good round.

## H2 Find anything you've saved

Before an agent reads your files, it makes a list of them: names, sizes, dates and places. It searches the list first and opens contents only in folders you named.

**You:** 1 step. Name the folders that count (for example Documents, Pictures, the drive's business folder) and any that are off limits (taxes, medical, another family member's).

**Your agent:** builds a catalog of those folders only, and never searches from the top of the disk. It answers "where is the lease from 2023?" from the catalog first, then opens only the likely files. For duplicates it reports same name and same size as candidates, and compares checksums before suggesting anything be removed. Removing stays your call. Folders you marked off limits are left out of the catalog entirely, not just hidden from answers.

**How you know it works:** ask for one file you know is there and one inside an off-limits folder. The first comes back with its path. The second comes back as "not in the catalog", with no glimpse of it.

**What we learned:** in November 2026 several abandoned agent searches that started from the top of the disk crawled slow external drives for hours and stalled the whole machine. Stopping them brought it back at once. Name the folders. In October 2026 an agent listed about 2 TiB of possible duplicate copies across our disks by name and size: that is a list to check, not a list to delete. Our own full file catalog was only partly built as of November 2026, so this lesson teaches the method, not a finished tool.

## H3 Phone footage to edited clips

Footage moves from the phone into one locked raw folder, nothing in it is edited in place, and no one's face goes anywhere until the person filming has said yes.

**You:** 2 steps.

1. Turn on folder sync from the phone (Syncthing, a photo backup app or similar) for the one folder you choose, and turn the consent switch on for that phone.
2. Review each rough cut before it goes anywhere.

**Your agent:** copies new files into a raw folder that is read-only, checks free disk space first, and works only on copies. It cuts rough clips (trims dead air, keeps the moments you marked) and puts the drafts where you review them. It posts nothing itself (lesson 12 in `lessons/`, drafts first). Anyone in a shot who didn't agree, children and guests above all, is a reason to hold the clip.

**How you know it works:** with the consent switch off, the agent lists no phone folder at all. Turn it on, record a ten-second test clip, and a rough cut appears in your review folder while the raw file stays unchanged (same checksum as when it arrived).

**What we learned:** we built this with the consent switch off by default and a local check for faces and motion. In November 2026 it had not yet carried a real job end to end, so treat it as untested. A related lesson from photos, the same month: when we ran a whole photo of a real vehicle through an image model to restyle it, the model quietly changed the vehicle itself, its paint and its details. Keep the real subject as an untouched layer and generate only around it.
