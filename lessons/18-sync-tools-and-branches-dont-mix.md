# 18. A synced checkout stays on the main branch

**The lesson:** If a sync tool commits and pushes for you, keep that checkout on main and do branch work in a separate worktree.

**Why:** A sync job pushes whatever is checked out. Switching branches or leaving edits in it can drop files from the synced side, break the sync for hours, and sweep unrelated changes into a commit.

**How to apply:** Create a worktree in another folder for any branch work. Never use `git add -A` or add a whole folder in the synced checkout; add named files.

**Example:** `git worktree add ../work-branch -b fix-links` and work there; the synced folder stays on main.
