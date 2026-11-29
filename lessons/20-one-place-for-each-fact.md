# 20. One place for each fact that goes stale

**The lesson:** Keep a stale-prone fact in one table with a read-only check, and link to it from everywhere else.

**Why:** A fact copied into five docs drifts in five ways, and nobody knows which copy is right. Acting on the wrong copy sends work to the wrong place.

**How to apply:** Keep one live-facts table with owner, check and last-verified date. Run the check before relying on a row. Update the row in the same change as the thing it describes.

**Example:** Row: "Site deploys from branch main to example.com. Check: curl -sI https://example.com. Verified 2027-03-01." Other docs say "see live-facts".
