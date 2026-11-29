# Recipe: a read-only supplier catalog for agents

A small server that lets an AI agent **search a supplier's catalog and read price and stock**. It cannot order, log in, or change anything. It has three tools: `search_products(query)`, `get_product(id)` and `list_categories()`.

## Who it is for

- **A small supplier** who wants customers' AI agents to find their products. Put your price list (or your shop) behind this and point people at it.
- **A buyer** who wants their own agent to check their suppliers' prices and stock without opening ten websites.

## Three sources (pick one per server)

| Source | Command | Notes |
|---|---|---|
| Price list file (CSV) | `python server.py csv sample/pricelist.csv` | Works offline. Columns: `sku,name,category,price,currency,stock,description`. |
| Shopify store | `python server.py shopify https://shop.example.com USD` | Reads the store's public `/products.json`. |
| WooCommerce store | `python server.py woo https://shop.example.com` | Reads the public Store API at `/wp-json/wc/store/products`. |

**Shopify and WooCommerce: read a store's feed only where the store publishes it and its terms allow. Check the store's terms yourself.** The code reads the site's robots.txt first and refuses an address it disallows, or if robots.txt can't be read (a missing file allows). It uses Python's standard parser: wildcard rules aren't applied, and redirects aren't re-checked. Many stores switch it off; if it returns an error, do not work around it. Ask the supplier for a price list instead.

**PDF price lists:** convert to CSV first (for example `pdftotext -layout list.pdf` and tidy, or a spreadsheet's PDF import), check it by eye, then use the CSV adapter. Automatic PDF reading is not built in, because a wrong price is worse than no price.

## Run it with Claude Code

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
claude mcp add supplier-catalog -- /full/path/.venv/bin/python /full/path/server.py csv /full/path/sample/pricelist.csv
```

Swap the last words for `shopify https://...` or `woo https://...`. Any MCP client that can start a stdio server works the same way. The only dependency is the `mcp` package, pinned to 2.3.0, the version the tests run on. The code also has a path for the 1.x layout; we have not tested it.

## What it returns

Each product has: `id`, `name`, `category`, `price`, `currency`, `stock`, `description`. In a CSV, `stock` is a number. For Shopify and WooCommerce it is the words "in stock" or "out of stock", because those public feeds do not give counts. Search needs every word you type to appear in the id, name, category or description. Results are capped at 100.

## Limits

- **Read-only by design.** No ordering, no carts, no logins, no private or customer-specific prices.
- **A snapshot.** The catalog is loaded when the server starts (up to 4 pages: 1,000 Shopify products, 400 WooCommerce). Restart to refresh.
- **Shopify price** is the lowest variant price. Variants are not listed separately.
- **Prices and stock may be stale or wrong at the source.** Treat them as a quote to confirm, not a promise.
- **No tax, shipping, or currency conversion.** Currency is as published (Shopify's feed does not state it, so pass it on the command line).
- **The sample list is made up.**

## Tests

```
.venv/bin/python tools/run-tests   # from the repo root; needs pytest and this recipe's requirements.txt
```

Tests use fixture files only; they never touch the network.

## Proof

Run on 2026-11-28 with `python proof.py` (starts the server over stdio on `sample/pricelist.csv` and calls each tool as a real MCP client). Tests: 5 passed. Output:

```
tools: ['search_products', 'get_product', 'list_categories']

> search_products {"query": "led"}
{
  "id": "AC-2001",
  "name": "LED bulb 9W warm white",
  "category": "Lighting",
  "price": 3.4,
  "currency": "USD",
  "stock": 860,
  "description": "E26 base 800 lumens"
}
{
  "id": "AC-2002",
  "name": "LED panel 600x600",
  "category": "Lighting",
  "price": 42.0,
  "currency": "USD",
  "stock": 15,
  "description": "Flat ceiling panel"
}

> get_product {"id": "AC-1002"}
{
  "id": "AC-1002",
  "name": "Brass ball valve 1/2 in",
  "category": "Plumbing",
  "price": 9.25,
  "currency": "USD",
  "stock": 0,
  "description": "Lead-free brass valve"
}

> list_categories {}
{
  "category": "Lighting",
  "products": 2
}
{
  "category": "Plumbing",
  "products": 2
}
{
  "category": "Tools",
  "products": 2
}
```
