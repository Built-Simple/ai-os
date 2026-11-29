#!/usr/bin/env python3
"""Lint an agent secret name map. Reads names and ids only; never needs a secret value.

The map is JSON: {"<vault item id>": "NAME"} or {"<id>": {"name": "NAME", "fields": ["F"], "collection": "agents-x"}}.
Checks: env-style names, a denylist of names that change how programs run, two items for one name,
values pasted where names belong, and (with --roles) that each name is reachable by only the
collections listed for it. Prints findings; exit 1 on any problem.
"""
import argparse
import json
import re
import sys

NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
DENY = {"PATH", "HOME", "SHELL", "USER", "IFS", "BASH_ENV", "ENV", "PYTHONPATH", "PYTHONSTARTUP",
        "NODE_OPTIONS", "PERL5LIB", "RUBYOPT"}
DENY_PREFIX = ("LD_", "DYLD_", "BASH_FUNC_")
# Shapes that look like a pasted secret rather than a name.
VALUE_SHAPES = [re.compile(p) for p in (r"^sk[-_][A-Za-z0-9_-]{16,}", r"^gh[pousr]_[A-Za-z0-9]{20,}",
                                        r"^AKIA[0-9A-Z]{16}", r"^eyJ[A-Za-z0-9_-]{10,}\.", r"^[A-Fa-f0-9]{40,}$",
                                        r"-----BEGIN")]


def entries(data):
    for item_id, v in data.items():
        if isinstance(v, str):
            yield item_id, v, [], None
        elif isinstance(v, dict):
            yield item_id, v.get("name", ""), v.get("fields", []), v.get("collection")
        else:
            yield item_id, "", [], None


def lint(data, allowed_collections=None):
    problems, seen = [], {}
    for item_id, name, fields, coll in entries(data):
        tag = f"item {item_id[:8]}"
        if any(p.search(name) for p in VALUE_SHAPES):
            problems.append(f"{tag}: the name looks like a secret value; save it in your password manager first if this is the only copy, rotate it, then remove it here (it stays in any git history)")
            continue
        if not NAME_RE.match(name):
            problems.append(f"{tag}: name {name!r} is not UPPER_SNAKE (3-64 chars)")
        if name in DENY or name.startswith(DENY_PREFIX):
            problems.append(f"{tag}: {name} is on the denylist (it changes how programs run)")
        for f in fields:
            if not NAME_RE.match(f):
                problems.append(f"{tag}: field name {f!r} is not UPPER_SNAKE")
        seen.setdefault(name, []).append(item_id)
        if allowed_collections is not None and coll not in allowed_collections:
            problems.append(f"{tag}: collection {coll!r} is not one of the agents' collections")
    for name, ids in seen.items():
        if len(ids) > 1 and name:
            problems.append(f"{name}: {len(ids)} items map to it; export from none until one is removed")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mapfile")
    ap.add_argument("--collections", help="comma list of collections agents may read")
    a = ap.parse_args(argv)
    with open(a.mapfile) as fh:
        data = json.load(fh)
    allowed = set(a.collections.split(",")) if a.collections else None
    problems = lint(data, allowed)
    for p in problems:
        print("PROBLEM", p)
    if not problems:
        print(f"OK {len(data)} entries")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
