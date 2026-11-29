"""Read-only supplier catalog MCP server (stdio).

  python server.py csv sample/pricelist.csv
  python server.py shopify https://shop.example.com [CURRENCY]
  python server.py woo https://shop.example.com
"""
import sys
from catalog import CsvCatalog, ShopifyCatalog, WooCatalog


def build(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    kind, src = argv[0], argv[1]
    if kind == "csv":
        return CsvCatalog(src)
    if kind == "shopify":
        return ShopifyCatalog(src, currency=argv[2] if len(argv) > 2 else None)
    if kind == "woo":
        return WooCatalog(src)
    raise SystemExit(__doc__)


def make_server(cat):
    try:  # mcp 2.x
        from mcp.server.mcpserver import MCPServer as Server
    except ImportError:  # mcp 1.x
        from mcp.server.fastmcp import FastMCP as Server
    mcp = Server("supplier-catalog")

    @mcp.tool()
    def search_products(query: str, limit: int = 20) -> list[dict]:
        """Search the catalog (all words must match name, category, id or description). Read-only."""
        return cat.search_products(query, limit)

    @mcp.tool()
    def get_product(id: str) -> dict:
        """Get one product by id/SKU with price and stock. Returns {} if not found."""
        return cat.get_product(id) or {}

    @mcp.tool()
    def list_categories() -> list[dict]:
        """List product categories with product counts."""
        return cat.list_categories()

    return mcp


if __name__ == "__main__":
    make_server(build(sys.argv[1:])).run()
