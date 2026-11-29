import json, os, sys, asyncio
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
from catalog import CsvCatalog, ShopifyCatalog, WooCatalog

def fx(n): return json.load(open(os.path.join(HERE, "fixtures", n)))
CSV = os.path.join(HERE, "..", "sample", "pricelist.csv")

def test_csv_search_get_categories():
    c = CsvCatalog(CSV)
    assert [p["id"] for p in c.search_products("led")] == ["AC-2001", "AC-2002"]
    assert c.search_products("led panel")[0]["price"] == 42.0
    assert c.get_product("AC-1002")["stock"] == 0
    assert c.get_product("nope") is None
    assert {x["category"]: x["products"] for x in c.list_categories()} == {"Lighting": 2, "Plumbing": 2, "Tools": 2}

def test_shopify_fixture_no_network():
    c = ShopifyCatalog("https://x.example", currency="USD", fetch=lambda u: fx("shopify.json"))
    p = c.get_product("111")
    assert p["price"] == 45.0 and p["stock"] == "in stock" and p["description"] == "Solid oak shelf"
    assert c.get_product(112)["stock"] == "out of stock"
    assert c.search_products("oak")[0]["id"] == "111"

def test_woo_fixture_no_network():
    c = WooCatalog("https://x.example", fetch=lambda u: fx("woo.json"))
    assert c.get_product("7")["price"] == 24.5
    assert c.get_product("8")["stock"] == "out of stock"
    assert [x["category"] for x in c.list_categories()] == ["Garden", "Uncategorised"]

def test_urls_are_read_only_gets():
    seen = []
    ShopifyCatalog("https://x.example/", fetch=lambda u: (seen.append(u), {"products": []})[1])
    assert seen == ["https://x.example/products.json?limit=250&page=1"]

def test_mcp_tools_registered_and_no_write_tools():
    from server import make_server
    names = {t.name for t in asyncio.run(make_server(CsvCatalog(CSV)).list_tools())}
    assert names == {"search_products", "get_product", "list_categories"}


import io
import urllib.error
import pytest
from catalog import RobotsDisallowed, http_get_json, robots_allows

URL = "https://x.example/products.json?limit=250&page=1"


def fake_opener(robots, log):
    """robots: text, an int (HTTP status) or an exception. Any other address returns an empty product list."""
    def open_(req, timeout=None):
        log.append(req.full_url)
        if req.full_url.endswith("/robots.txt"):
            if isinstance(robots, Exception):
                raise robots
            if isinstance(robots, int):
                raise urllib.error.HTTPError(req.full_url, robots, "x", {}, None)
            return io.BytesIO(robots.encode())
        return io.BytesIO(b'{"products": []}')
    return open_


@pytest.mark.parametrize("robots,ok", [
    ("User-agent: *\nDisallow: /cart\n", True), ("", True), (404, True), (410, True),
    ("User-agent: *\nDisallow: /products.json\n", False), ("User-agent: *\nDisallow: /\n", False),
    (401, False), (403, False), (500, False), (503, False), (urllib.error.URLError("down"), False), (TimeoutError(), False)])
def test_robots_decides(robots, ok):
    assert robots_allows(URL, fake_opener(robots, [])) is ok


def test_disallowed_address_is_never_fetched():
    log = []
    with pytest.raises(RobotsDisallowed):
        http_get_json(URL, opener=fake_opener("User-agent: *\nDisallow: /\n", log))
    assert log == ["https://x.example/robots.txt"]


def test_allowed_address_is_fetched_after_robots():
    log = []
    assert http_get_json(URL, opener=fake_opener("", log)) == {"products": []}
    assert log == ["https://x.example/robots.txt", URL]
