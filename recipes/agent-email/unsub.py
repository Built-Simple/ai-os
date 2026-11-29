#!/usr/bin/env python3
"""Pick a safe one-click unsubscribe target from message HEADERS (never the body).

Rules (RFC 8058): the message must carry both List-Unsubscribe with an https URL and
List-Unsubscribe-Post: List-Unsubscribe=One-Click. mailto: targets are never used, since the
sender picked the address and your mailbox would send mail for them. The URL host must be on a
list of bulk-mail platforms you chose (allow_hosts), and the sender must not be on your vendor list.
"""
import re
import sys
from urllib.parse import urlparse


def one_click_target(headers, allow_hosts, vendor_domains=()):
    h = {k.lower(): v for k, v in headers.items()}
    lu, post = h.get("list-unsubscribe", ""), h.get("list-unsubscribe-post", "")
    if "list-unsubscribe=one-click" not in post.lower().replace(" ", ""):
        return None
    sender = re.search(r"@([\w.-]+)", h.get("from", ""))
    dom = sender.group(1).lower() if sender else ""
    if any(dom == v or dom.endswith("." + v) for v in vendor_domains):
        return None
    for url in re.findall(r"<([^>]+)>", lu):
        u = urlparse(url.strip())
        if u.scheme != "https" or not u.hostname:
            continue
        host = u.hostname.lower()
        if any(host == a or host.endswith("." + a) for a in allow_hosts):
            return url.strip()
    return None


if __name__ == "__main__":
    print("library only; see test_recipe.py", file=sys.stderr)
    sys.exit(2)
