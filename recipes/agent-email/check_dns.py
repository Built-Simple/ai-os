#!/usr/bin/env python3
"""Check a mail domain's SPF, DKIM and DMARC records. Prints findings, never secrets.

Usage:
  check_dns.py example.com --selector mail            # live lookup through `dig`
  check_dns.py example.com --selector mail --from-file records.json
records.json maps a DNS name to a list of TXT strings, for offline tests:
  {"example.com": ["v=spf1 ..."], "_dmarc.example.com": ["v=DMARC1; ..."]}
Exit code 0 = no problems, 1 = at least one FAIL.
"""
import argparse
import json
import re
import subprocess
import sys

OK, WARN, FAIL = "OK", "WARN", "FAIL"


def check_spf(txts):
    spf = [t for t in txts if t.lower().startswith("v=spf1")]
    if not spf:
        return [(FAIL, "no SPF record (a TXT starting v=spf1)")]
    if len(spf) > 1:
        return [(FAIL, "more than one SPF record; receivers treat that as a permanent error. Merge them into one")]
    s = spf[0].lower()
    out = []
    lookups = len(re.findall(r"\b(include:|a\b|mx\b|ptr\b|exists:|redirect=)", s))
    if lookups > 10:
        out.append((FAIL, f"about {lookups} DNS lookups; the limit is 10"))
    if re.search(r"(^|\s)\+all\b", s) or re.search(r"(^|\s)\?all\b", s):
        out.append((FAIL, "SPF ends in +all or ?all, which lets anyone send as you"))
    elif s.rstrip().endswith("~all"):
        out.append((OK, "SPF present, ends in ~all (soft fail; fine while testing)"))
    elif s.rstrip().endswith("-all"):
        out.append((OK, "SPF present, ends in -all (hard fail)"))
    else:
        out.append((WARN, "SPF has no closing all mechanism"))
    return out


def parse_tags(rec):
    tags = {}
    for part in rec.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            tags[k.strip().lower()] = v.strip()
    return tags


def check_dkim(txts):
    rec = [t for t in txts if "v=dkim1" in t.lower() or "p=" in t.lower()]
    if not rec:
        return [(FAIL, "no DKIM record at selector._domainkey (check the selector name your provider gave you)")]
    tags = parse_tags(rec[0])
    if not tags.get("p"):
        return [(FAIL, "DKIM record has an empty p= (the key was revoked)")]
    return [(OK, "DKIM public key published")]


def check_dmarc(txts):
    rec = [t for t in txts if t.lower().startswith("v=dmarc1")]
    if not rec:
        return [(FAIL, "no DMARC record at _dmarc")]
    if len(rec) > 1:
        return [(FAIL, "more than one DMARC record")]
    tags = parse_tags(rec[0])
    pol = tags.get("p", "").lower()
    if pol not in ("none", "quarantine", "reject"):
        return [(FAIL, "DMARC has no valid p= policy")]
    out = [(OK, f"DMARC present, policy p={pol}")]
    if pol == "none":
        out.append((WARN, "p=none only monitors; move to quarantine once reports look clean"))
    if "rua" not in tags:
        out.append((WARN, "no rua= address, so you will not receive aggregate reports"))
    return out


def dig_txt(name):
    try:
        r = subprocess.run(["dig", "+short", "TXT", name], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return []
    out = []
    for line in r.stdout.splitlines():
        out.append("".join(re.findall(r'"([^"]*)"', line)))
    return [o for o in out if o]


def run(domain, selector, lookup):
    results = []
    results += [("SPF",) + f for f in check_spf(lookup(domain))]
    if selector:
        results += [("DKIM",) + f for f in check_dkim(lookup(f"{selector}._domainkey.{domain}"))]
    else:
        results.append(("DKIM", WARN, "no --selector given, DKIM not checked"))
    results += [("DMARC",) + f for f in check_dmarc(lookup(f"_dmarc.{domain}"))]
    return results


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--selector")
    ap.add_argument("--from-file")
    a = ap.parse_args(argv)
    if a.from_file:
        with open(a.from_file) as fh:
            data = json.load(fh)
        lookup = lambda n: data.get(n, [])  # noqa: E731
    else:
        lookup = dig_txt
    res = run(a.domain, a.selector, lookup)
    for kind, level, msg in res:
        print(f"{level:4} {kind}: {msg}")
    return 1 if any(r[1] == FAIL for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
