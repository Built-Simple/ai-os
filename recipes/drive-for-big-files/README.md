# Recipe: Drive (or any rclone remote) for big files

**What it is.** Git carries text; a cloud drive carries everything big: video, photos, audio, archives, backups. Agents
move files between your machine and the drive with `rclone`, prove each copy with checksums, and leave a small text
pointer in git. The same method works for any rclone remote (Drive, S3, B2, Dropbox, an SFTP box).

| | |
|---|---|
| **Time** | ~30 min for the OAuth client and first copy |
| **Money** | $0 on a personal Drive within its quota; paid storage if you outgrow it |
| **Hardware** | Any machine with `rclone` installed |
| **Tier** | **Free** (this README). Do-with-us: we set up the remote and verified-copy jobs. Do-for-you: we run it |

## Size rules

| Kind | Goes in | Limit |
|---|---|---|
| Text (Markdown, JSON, code, small CSV) | git | up to a few MB per file. Over ~5 MB: compress, split, or move to the drive |
| Images in docs | git only if small (< 1 MB, needed to render the doc) | otherwise the drive |
| Video, audio, raw photos, archives, DB dumps, backups | the drive | any size |
| Anything secret | neither; use a vault | - |

In git, keep a small pointer file (`path`, size, sha256, date) so agents can find the big file.
`verified_copy.py` refuses text files over the limit so a dump does not slip into history.

## rclone setup with your own OAuth client

Use your own Google OAuth client, not rclone's shared one: the shared client shares Google's rate limits with every
other rclone user. In our own run on 2026-11-25, a Drive copy on the shared client hit Google's per-minute quota (a 403)
within about a minute; rclone's own "Making your own client_id" docs page explains the setup.

1. In Google Cloud console create a project, enable the **Google Drive API**, set up the OAuth consent screen
   (External, add yourself as a test user, or publish for stability so tokens do not expire every 7 days), and create
   an **OAuth client ID** of type *Desktop app*. Note the client id and secret; treat the secret like a password.
2. `rclone config` -> new remote `gdrive`, type `drive`. Paste **your** client id and secret when asked.
3. Choose the scope (next section), finish the browser consent (on a headless box use `rclone authorize "drive" ...` on a
   machine with a browser and paste the token back).
4. Test: `rclone lsd gdrive:` lists folders. Back up `rclone config` output (it contains the token) in a vault, not in git.

## Scopes: read-only versus write

| rclone scope | Can | Use for |
|---|---|---|
| `drive.readonly` | list and download | agents that only read (analysis, search, review) |
| `drive.file` | read/write only files this client created | upload-only agents; safest write scope |
| `drive` | everything in the Drive | the one trusted copy/verify job, if it must touch files you put there by hand |

Make **one remote per role** (`gdrive-ro:`, `gdrive-rw:`) and hand an agent only the remote it needs. Never run
`rclone link`, share a folder, or change permissions as part of an unattended job.

## Folder conventions

```
gdrive:AI-OS/
  inbox/<source>/        one folder per source (phone, camera, email-attachments, a client); sources write, agents read
  handoff/               big files passed between agents; a text note in git's agents/<name>/inbox/ says what is here
  archive/<yyyy-mm>/     verified, processed files moved here (not deleted)
  backups/<host>/        dated backups
  README.txt             what each folder is, who writes it
```

Rules: a source only writes to its own inbox; an agent that processes a file moves it to `archive/` (or the drive's
trash) *after* the checksum passes; names carry dates (`2026-11-23_clip01.mp4`); never rename a file in place after
another agent has recorded its hash.

## Verified copies

`verified_copy.py SRC REMOTE:PATH` runs `rclone copy`, then `rclone check --one-way --checksum`, and only with
`--delete-source` removes the local files, and only if the check passed:

```bash
python3 verified_copy.py /data/outbox/shoot-0123 gdrive-rw:AI-OS/archive/2026-11/shoot-0123 --delete-source
```

Exit 0 means copied and verified; 1 means a copy or check failed and nothing local was touched; 2 means bad input.
`--download` reads the remote copy back for a byte-level check (slower; use it for the files you cannot recreate).
Drive stores MD5, so `--checksum` compares real hashes; on a remote without a shared hash rclone falls back to size, so use `--download` there.
Use `copy`, never `sync`, for unattended jobs: `sync` deletes on the far side. Use `--drive-use-trash=true` when removing from Drive so a mistake is recoverable.

## Connector-based access

Some harnesses reach Drive through a built-in connector (sign in once in the app) instead of rclone. For reading and
writing documents this needs no extra approvals or OAuth client setup, and it is the simplest path for chat-style
agents. It is poorer for large files and bulk moves, can only do what the connector exposes, and the agent cannot verify hashes, so use rclone for media and backups and the connector for documents.

## Steps for your agent

1. Do the OAuth setup above (you do the console clicks; the agent cannot sign in for you).
2. `rclone config` the remote(s); run `rclone lsd` to test.
3. Create the folder layout with `rclone mkdir`; put its explanation in `README.txt`.
4. Copy `verified_copy.py` to `tools/`; run `tools/run-tests` (6 tests; needs rclone).
5. Make a timer or hand-off that moves each inbox's new files through `verified_copy.py` and records a pointer in git.

## Verification

- Tests pass. `rclone lsd gdrive:` works from the agent's environment.
- Copy a test folder; `rclone check` passes; edit one byte on the remote and confirm `verified_copy.py` returns 1 and keeps the source (the tests do this).
- `rclone config show` is nowhere in git or chat logs.

## Failure modes

- **Token expired after 7 days.** The consent screen is still in "testing". Publish it, or re-authorize.
- **`rateLimitExceeded` / 403.** Shared client id, or too many parallel transfers. Use your own client; `--transfers 2 --tpslimit 5`.
- **Quota full.** Archive or buy storage; the check fails safe because nothing is deleted before it passes.
- **Folders shared by mistake.** Never let jobs call `rclone link` or change permissions; review sharing quarterly.
- **Duplicate names.** Drive allows two files with one name; `rclone check` reports it. Keep dated, unique names.
- **Secret in config.** `rclone.conf` holds tokens: mode 600, outside any git repo, backed up in a vault.
