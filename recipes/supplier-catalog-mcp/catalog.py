"""Read-only supplier catalog adapters. Standard library only; no writes anywhere."""
import csv, json, re, urllib.error, urllib.request, urllib.parse, urllib.robotparser

FIELDS = ("id", "name", "category", "price", "currency", "stock", "description")


def _num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _strip(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def _norm(**kw):
    return {k: kw.get(k) for k in FIELDS}


class Catalog:
    """Holds normalised products; subclasses fill self.items."""
    items = ()

    def search_products(self, query, limit=20):
        words = [w for w in re.split(r"\s+", (query or "").lower().strip()) if w]
        out = []
        for p in self.items:
            hay = " ".join(str(p.get(k) or "") for k in ("id", "name", "category", "description")).lower()
            if all(w in hay for w in words):
                out.append(p)
        return out[: max(1, min(int(limit), 100))]

    def get_product(self, id):
        for p in self.items:
            if str(p["id"]) == str(id):
                return p
        return None

    def list_categories(self):
        counts = {}
        for p in self.items:
            c = p.get("category") or "Uncategorised"
            counts[c] = counts.get(c, 0) + 1
        return [{"category": c, "products": n} for c, n in sorted(counts.items())]


class CsvCatalog(Catalog):
    """Columns: sku,name,category,price,currency,stock,description (extra columns ignored)."""
    def __init__(self, path):
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.items = [_norm(id=r.get("sku") or r.get("id"), name=r.get("name"),
                            category=r.get("category"), price=_num(r.get("price")),
                            currency=r.get("currency") or None, stock=_stock(r.get("stock")),
                            description=r.get("description")) for r in rows if (r.get("sku") or r.get("id"))]


def _stock(v):
    n = _num(v)
    return int(n) if n is not None else None


USER_AGENT = "supplier-catalog-mcp/0.1 (read-only)"


class RobotsDisallowed(Exception):
    """The site's robots.txt does not allow this address, or it could not be read."""


def robots_allows(url, opener=urllib.request.urlopen, timeout=15):
    """Read the site's robots.txt and ask it about `url`. No file (404 and other 4xx) allows; 401/403, a server error or
    no answer refuses. Only the plain rules Python's urllib.robotparser understands are applied."""
    u = urllib.parse.urlparse(url)
    req = urllib.request.Request(f"{u.scheme}://{u.netloc}/robots.txt", headers={"User-Agent": USER_AGENT})
    rp = urllib.robotparser.RobotFileParser()
    try:
        with opener(req, timeout=timeout) as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        return 400 <= e.code < 500 and e.code not in (401, 403)
    except (urllib.error.URLError, OSError):
        return False
    return rp.can_fetch(USER_AGENT, url)


def http_get_json(url, timeout=15, opener=urllib.request.urlopen):
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise ValueError("only http(s) URLs")
    if not robots_allows(url, opener, timeout):
        raise RobotsDisallowed("robots.txt does not allow this address (or could not be read); ask the supplier for a price list instead")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with opener(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def parse_shopify(data, currency=None):
    items = []
    for p in data.get("products", []):
        variants = p.get("variants") or []
        prices = [x for x in (_num(v.get("price")) for v in variants) if x is not None]
        avail = [v.get("available") for v in variants if "available" in v]
        items.append(_norm(id=str(p.get("id")), name=p.get("title"), category=p.get("product_type") or None,
                           price=min(prices) if prices else None, currency=currency,
                           stock="in stock" if any(avail) else ("out of stock" if avail else None),
                           description=_strip(p.get("body_html"))))
    return items


def parse_woo(data):
    items = []
    for p in data:
        pr = p.get("prices") or {}
        minor = pr.get("currency_minor_unit", 2)
        raw = _num(pr.get("price"))
        cats = [c.get("name") for c in p.get("categories") or []]
        items.append(_norm(id=str(p.get("id")), name=p.get("name"), category=cats[0] if cats else None,
                           price=raw / (10 ** minor) if raw is not None else None,
                           currency=pr.get("currency_code"),
                           stock="in stock" if p.get("is_in_stock") else "out of stock",
                           description=_strip(p.get("short_description") or p.get("description"))))
    return items


class ShopifyCatalog(Catalog):
    """Only for stores that publish /products.json and whose terms allow it. robots.txt is checked on every fetch."""
    def __init__(self, base_url, currency=None, fetch=http_get_json, max_pages=4):
        base = base_url.rstrip("/")
        self.items = []
        for page in range(1, max_pages + 1):
            chunk = parse_shopify(fetch(f"{base}/products.json?limit=250&page={page}"), currency)
            self.items += chunk
            if len(chunk) < 250:
                break


class WooCatalog(Catalog):
    """WooCommerce Store API, public read-only: /wp-json/wc/store/products."""
    def __init__(self, base_url, fetch=http_get_json, max_pages=4):
        base = base_url.rstrip("/")
        self.items = []
        for page in range(1, max_pages + 1):
            chunk = parse_woo(fetch(f"{base}/wp-json/wc/store/products?per_page=100&page={page}"))
            self.items += chunk
            if len(chunk) < 100:
                break
