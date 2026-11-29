# Live facts (<YYYY-MM-DD>)

One row per fact that goes stale. **Before relying on one, run its check. When you change the thing, change the row and
the date.** Rows marked *unverified* could not be checked on the date shown. Method: `method/live-facts.md`.

The rows below are made-up examples. Replace them.

| Thing | Current fact | How to verify (read-only) | Owner | Last verified |
|---|---|---|---|---|
| Website hosting | The site deploys from the `main` branch of `example-org/website` to the host at example.com | `curl -sI https://www.example.com \| head -1` returns 200; the footer shows the latest commit id | owner | 2027-03-01 |
| Email sending account | Newsletters go out from `hello@example.com` through the mail provider's account named "Shop" | Mail provider dashboard, Settings, Sending domain shows "verified" | owner | 2027-03-01 |
| Nightly backup | `backup.timer` runs at 02:00 and writes to the second disk | `systemctl list-timers backup.timer`; `ls -l /backup/latest` shows today's date | agent | 2027-03-01 *(unverified: disk offline)* |
