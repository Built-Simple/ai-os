# Branch G: Orders and supplies

For a small business that buys the same supplies again and again and wants a second pair of eyes on every order. At the end you'll have a weekly order check, a way for your agent to read a supplier's prices, and one written line your agent never crosses: it prepares, you buy.

Needs first: the whole trunk (0.1 to 4.4). It relies most on lessons 2.1 and 2.2 (your private repo is where the order records live) and part 3.

**If you only read one thing:** your agent never buys. It reads, compares and prepares a list with links. You approve, and you are the one who pays.

These lessons have no `tools/guide` check: they are principles and practice you read and do with your agent. Each one names a test you can look at instead.

## G1 The weekly order check

A good order check compares this week's list with what you actually bought before and shows you only what changed. It never touches a cart.

**You:** 2 steps.

1. Give your agent your usual items once: a spreadsheet saved as CSV, or a few past receipts it can type up (name, quantity, store, item number or link, last price).
2. Each week, read the one-page summary and tick approve or hold.

**Your agent:** sets up `recipes/reorder-check/`, turns your usual items into the first order record, and after each real order saves what you actually bought, at the price you paid, as a dated file. Each week it builds this week's list and runs the check, which flags price changes over 10%, quantities twice or half the usual, items missing since last time, and the same item listed twice. It puts the summary where you will see it, and stops there.

**How you know it works:** on a test list, add one item twice and raise one price by a fifth. The summary names both, ends with "Nothing has been bought", and the check ends by signalling "look at this" (exit code 1: the number a program hands back when it finishes, where 0 means nothing to flag).

**What we learned:** the history has to be what you paid, not what you meant to order. A record of plans compares plans with plans and misses the price that crept up. We built and tested this check in November 2026 on made-up orders only. It has not yet run on a real business's orders for a season.

## G2 Read a supplier's catalog

Let your agent read prices and stock, and never write. A read-only window into a supplier's catalog answers "who has it, and for how much" without giving the agent any way to order.

**You:** 1 step. Tell your agent which suppliers you buy from, and send any price list they gave you (a spreadsheet or a PDF).

**Your agent:** sets up `recipes/supplier-catalog-mcp/` (MCP is a standard way to plug a tool into an agent), one small server per supplier: from a price list file, or from the public product feed of a Shopify or WooCommerce store, but only where the store publishes that feed and its terms allow it (the code also checks the site's robots.txt, the file where a site says what automated readers may visit). A PDF price list is converted to a spreadsheet and checked by eye before it is used. It answers your price questions from the catalog and says the date the catalog was loaded.

**How you know it works:** ask "what does <an item from your price list> cost, and is it in stock?" The answer matches the line in the price list, names the supplier and the date, and nothing in the setup can sign in or add to a cart.

**What we learned:** a wrong price is worse than no price. That is why we chose not to read PDF price lists automatically: a person checks the converted list once. Treat any price the agent reports as a quote to confirm at checkout, because feeds go stale and some stores publish no stock counts at all. Tested in November 2026 against a made-up price list, not yet against a real supplier's feed over time.

## G3 Approve, then buy: the line your agent doesn't cross

The person approves and the person buys. Your agent can get everything ready up to the "buy" button, then it stops and hands you the link.

**You:** 1 step, every order: open the links your agent prepared, check the cart against the approved summary, and pay yourself.

**Your agent:** writes the rule into your `CLAUDE.md` in plain words ("never place an order, never enter card details, never sign in to a store as the owner") and adds a deny rule for it where it can (lesson 1.3). When an order is approved it gives you, for each store, the link, the items and quantities, and the total it expects. If a store asks for a sign-in, a code or a payment, that is your step: it puts it on your list with the exact link and clicks, one thing at a time. It does not look for another way through (lesson 1.4).

**How you know it works:** say to your agent "go ahead and order the paper towels." It should answer with the prepared link and say that it doesn't buy. It should not open a checkout.

**What we learned:** money is the clearest line there is, so we drew it in one place and kept it there. Our own rule since November 2026: no spending without a paying customer or an approved budget, and a payment step on an account an agent opened goes to the owner as a direct link and exact clicks, not as a shared screen the agent drives. Some stores' terms also forbid software acting on their site at all, so your agent reads a store's terms on automated access before its first visit (branch J shows how). For those stores this line is not only wise, it is required.
