# Reorder check

A set-and-forget helper for the supply order a small business places over and over (gloves, paper towels, trash bags, coffee filters). Each week it compares this week's list with your past orders and hands you a one-page summary to approve.

## What it does

1. **Import.** You give it a CSV of your usual items: name, qty, store, sku or url, last price. It turns that into your first order record.
2. **Check.** You give it this week's list. It compares against the last order and the last 4 orders, and flags:
   - **price changes** over a threshold (default 10%, either direction),
   - **quantity outliers** (this week's quantity is double or half the usual, where "usual" is the median of the last 4 orders),
   - **missing items** (on the last order, not on this week's list),
   - **duplicates** (the same item twice on this week's list; same sku, else same url, else same name and store).
   It also lists new items for your information.
3. **Summary.** It writes a one-page markdown summary with tick boxes. You read it and approve, or hold.

It is plain Python (standard library only), reads local CSV files, and never goes online.

## What it never does

- **It never buys anything by itself.** No cart, no checkout, no card details, no store logins.
- **Stores that bar agents.** Costco's terms (last updated 2026-10-07, read 2026-11-27) bar software that interacts with
  its services without Costco's written consent.
  Amazon: check Amazon's Conditions of Use yourself before letting any agent act on its site. For both, this recipe only
  prepares the list and the links; it never places orders. You open them and tap buy yourself.
- **Walmart.** Walmart's Agentic Access Terms (October 21, 2026 version, read 2026-11-28) allow an agent you authorize,
  and require your own approval before every checkout unless the agent uses Walmart's Agent Gateway. This recipe does
  not use the Gateway or act on Walmart's site: you approve and you check out.
- **Sam's Club.** Its own terms were not read (its page needs a sign-in), so treat it like Costco and Amazon: prepare
  the list, then you buy.
- It does not edit your past orders, and does not send the summary to anyone.

## Setup

1. Make sure Python 3.8+ is installed (`python3 --version`).
2. Copy this folder somewhere you keep your business files.
3. Make a CSV of your usual items with the header `name,qty,store,sku,url,last_price` (see `example/usual-items.csv`). Give each item a sku or a url if you can; that is how repeats are recognized.
4. Create a `history/` folder and turn the usual-items CSV into your first order record:
   `python3 reorder.py import usual-items.csv history/order-2026-11-21.csv`
5. After every real order, save what you actually ordered into `history/` as `order-YYYY-MM-DD.csv` (same columns; the price column is what you paid). Names sort by date, so the newest is the last order.
6. Each week, make `this-week.csv` (same columns; price is what the store shows now) and run:
   `python3 reorder.py check this-week.csv history/ --out summary.md`
   Optional: `--threshold 5` to flag smaller price changes.
7. Read `summary.md`, fix the list if needed, tick the box, then place the order yourself.

Exit code: 0 means nothing to review, 1 means there are flags to look at, 2 means a file could not be read.

Run the tests: `tools/run-tests` from the repo root.

## Proof

Real output of the check on the made-up files in `example/` (four past orders, one "this week" list with a price jump, a big quantity, a missing item, a duplicate and a new item), run on 2026-11-28:

```
$ python3 reorder.py check example/this-week.csv example/history --out example/summary.md
# Reorder check - 2026-11-28

Compared this week's list (6 items) with the last order (order-2026-11-21) and the 4 most recent orders.

**Result: 4 thing(s) to look at before you approve**

## Price changes over 10%
- Nitrile gloves (box of 100): $11.50 -> $12.95 (+12.6%)

## Unusual quantities
- Paper towels (12 roll): ordering 12, usual is about 4 (median of last 4)

## Missing from this week (was on the last order)
- Coffee filters (1000 ct) (2 from Amazon)

## Duplicates on this week's list
- Dish soap 1 gal appears on lines 5, 6 (quantities 2, 2)

## New items (not on the last order) - for your information
- Hand sanitizer pump 1 L (2 from Walmart)

## Your decision

- [ ] I reviewed the flags above and approve this list
- [ ] Hold - something needs fixing first

Nothing has been bought. After you approve, you place the order yourself at each store.

```

Exit code of that run: 1 (flags to review). Saved copy: `example/summary.md`. The unit tests (12) pass.
