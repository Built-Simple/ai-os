#!/usr/bin/env python3
"""reorder-check: compare this week's supply list to the last order.

Pure standard library. It reads CSV files and writes a markdown summary.
It never buys anything and never touches the internet.

  python3 reorder.py import usual-items.csv history/order-YYYY-MM-DD.csv
  python3 reorder.py check this-week.csv history/ [--threshold 10] [--out summary.md]

Exit codes: 0 = nothing to review, 1 = flags to review, 2 = bad input.
"""
import argparse
import csv
import datetime
import glob
import os
import statistics
import sys

PRICE_ALIASES = ("price", "last_price", "last price")
NEEDED = ("name", "qty", "store")


class InputError(Exception):
    pass


def _norm(s):
    return " ".join((s or "").lower().split())


def item_key(row):
    """Identity of an item: sku, else url, else normalized name + store."""
    if row["sku"]:
        return "sku:" + _norm(row["sku"])
    if row["url"]:
        return "url:" + row["url"].strip().lower()
    return "name:" + _norm(row["name"]) + "|" + _norm(row["store"])


def _num(text, what, line, path):
    try:
        return float(str(text).replace("$", "").replace(",", "").strip())
    except ValueError:
        raise InputError("%s line %d: %s %r is not a number" % (path, line, what, text))


def read_list(path):
    """Read a list CSV into a list of normalized dict rows."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise InputError("%s is empty" % path)
            head = {}
            for h in reader.fieldnames:
                k = _norm(h).replace(" ", "_")
                head.setdefault("price" if k == "last_price" else k, h)
            missing = [c for c in NEEDED if c not in head]
            if missing:
                raise InputError("%s is missing column(s): %s" % (path, ", ".join(missing)))
            rows = []
            for n, raw in enumerate(reader, start=2):
                g = lambda c: (raw.get(head[c]) or "").strip() if c in head else ""
                if not any(g(c) for c in ("name", "qty", "sku", "url")):
                    continue
                row = {"name": g("name"), "store": g("store"), "sku": g("sku"),
                       "url": g("url"), "line": n, "price": None}
                if not row["name"]:
                    raise InputError("%s line %d: name is empty" % (path, n))
                row["qty"] = _num(g("qty"), "qty", n, path)
                if row["qty"] < 0:
                    raise InputError("%s line %d: qty is negative" % (path, n))
                if g("price"):
                    row["price"] = _num(g("price"), "price", n, path)
                row["key"] = item_key(row)
                rows.append(row)
            return rows
    except OSError as e:
        raise InputError("cannot read %s: %s" % (path, e.strerror))


def load_history(path):
    """Return past orders, oldest first, as [(label, rows)]. path = folder or one file."""
    files = [path] if os.path.isfile(path) else sorted(glob.glob(os.path.join(path, "*.csv")))
    if not files:
        raise InputError("no order CSV files found in %s" % path)
    return [(os.path.splitext(os.path.basename(f))[0], read_list(f)) for f in files]


def _collapse(rows):
    out = {}
    for r in rows:
        if r["key"] in out:
            out[r["key"]]["qty"] += r["qty"]
        else:
            out[r["key"]] = dict(r)
    return out


def check(this_rows, history, threshold_pct=10.0, outlier_ratio=2.0):
    """Return a dict of flags. history is oldest-first [(label, rows)]."""
    recent = history[-4:]
    last_label, last_rows = recent[-1]
    last = _collapse(last_rows)
    seen, dups = {}, []
    for r in this_rows:
        seen.setdefault(r["key"], []).append(r)
    for k, rs in seen.items():
        if len(rs) > 1:
            dups.append({"name": rs[0]["name"], "lines": [r["line"] for r in rs],
                         "qty_each": [r["qty"] for r in rs]})
    this = _collapse(this_rows)

    price, qty, missing, new = [], [], [], []
    for k, r in this.items():
        old = last.get(k)
        if old is None:
            new.append({"name": r["name"], "qty": r["qty"], "store": r["store"]})
        elif r["price"] is not None and old["price"]:
            pct = (r["price"] - old["price"]) / old["price"] * 100
            if abs(pct) > threshold_pct:
                price.append({"name": r["name"], "old": old["price"], "new": r["price"], "pct": pct})
        if len(seen[k]) > 1:
            continue  # already reported as a duplicate; do not double-flag quantity
        past = [_collapse(rows)[k]["qty"] for _, rows in recent if k in _collapse(rows)]
        if past:
            med = statistics.median(past)
            if med > 0 and (r["qty"] >= med * outlier_ratio or r["qty"] <= med / outlier_ratio):
                qty.append({"name": r["name"], "qty": r["qty"], "median": med, "n": len(past)})
            elif med == 0 and r["qty"] > 0:
                qty.append({"name": r["name"], "qty": r["qty"], "median": med, "n": len(past)})
    for k, o in last.items():
        if k not in this:
            missing.append({"name": o["name"], "qty": o["qty"], "store": o["store"]})
    return {"last_order": last_label, "orders_used": len(recent), "threshold": threshold_pct,
            "price": price, "qty": qty, "missing": missing, "duplicates": dups, "new": new,
            "total_lines": len(this)}


def flag_count(res):
    return sum(len(res[k]) for k in ("price", "qty", "missing", "duplicates"))


def render(res, today=None):
    today = today or datetime.date.today().isoformat()
    n = flag_count(res)
    L = ["# Reorder check - %s" % today, "",
         "Compared this week's list (%d items) with the last order (%s) and the %d most recent orders."
         % (res["total_lines"], res["last_order"], res["orders_used"]), ""]
    L.append("**Result: %s**" % ("nothing to review" if n == 0 else "%d thing(s) to look at before you approve" % n))
    L.append("")
    sections = [
        ("Price changes over %g%%" % res["threshold"], res["price"],
         lambda x: "- %s: $%.2f -> $%.2f (%+.1f%%)" % (x["name"], x["old"], x["new"], x["pct"])),
        ("Unusual quantities", res["qty"],
         lambda x: "- %s: ordering %g, usual is about %g (median of last %d)" % (x["name"], x["qty"], x["median"], x["n"])),
        ("Missing from this week (was on the last order)", res["missing"],
         lambda x: "- %s (%g from %s)" % (x["name"], x["qty"], x["store"])),
        ("Duplicates on this week's list", res["duplicates"],
         lambda x: "- %s appears on lines %s (quantities %s)" % (
             x["name"], ", ".join(map(str, x["lines"])), ", ".join("%g" % q for q in x["qty_each"]))),
        ("New items (not on the last order) - for your information", res["new"],
         lambda x: "- %s (%g from %s)" % (x["name"], x["qty"], x["store"])),
    ]
    for title, items, fmt in sections:
        L.append("## " + title)
        L.extend([fmt(i) for i in items] or ["- none"])
        L.append("")
    L += ["## Your decision", "",
          "- [ ] I reviewed the flags above and approve this list",
          "- [ ] Hold - something needs fixing first", "",
          "Nothing has been bought. After you approve, you place the order yourself at each store.", ""]
    return "\n".join(L)


def cmd_import(args):
    rows = read_list(args.usual)
    for r in rows:
        if r["price"] is None:
            raise InputError("%s line %d: last price is empty" % (args.usual, r["line"]))
    with open(args.dest, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "qty", "store", "sku", "url", "price"])
        for r in rows:
            w.writerow([r["name"], "%g" % r["qty"], r["store"], r["sku"], r["url"], "%.2f" % r["price"]])
    print("imported %d items from %s into %s" % (len(rows), args.usual, args.dest))
    return 0


def cmd_check(args):
    res = check(read_list(args.this_week), load_history(args.history), args.threshold)
    text = render(res, args.date)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    return 1 if flag_count(res) else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("import", help="turn your usual-items CSV into the first order record")
    a.add_argument("usual"); a.add_argument("dest")
    c = sub.add_parser("check", help="compare this week's list to past orders")
    c.add_argument("this_week"); c.add_argument("history", help="folder of past order CSVs (or one file)")
    c.add_argument("--threshold", type=float, default=10.0, help="price change percent to flag (default 10)")
    c.add_argument("--out", help="also write the summary to this markdown file")
    c.add_argument("--date", help="date for the heading (default today)")
    args = p.parse_args(argv)
    try:
        return {"import": cmd_import, "check": cmd_check}[args.cmd](args)
    except InputError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
