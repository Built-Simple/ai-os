import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
async def main():
    p = StdioServerParameters(command=sys.executable, args=["server.py","csv","sample/pricelist.csv"])
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("tools:", [t.name for t in (await s.list_tools()).tools])
            for n, a in [("search_products",{"query":"led"}),("get_product",{"id":"AC-1002"}),("list_categories",{})]:
                res = await s.call_tool(n, a)
                print(f"\n> {n} {json.dumps(a)}")
                for c in res.content: print(c.text)
asyncio.run(main())
