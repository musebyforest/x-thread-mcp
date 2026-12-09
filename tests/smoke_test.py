"""Smoke test: start the server in-process via FastMCP's client and call
each tool once. Also exercises the bad-input error path.

Run:  python tests/smoke_test.py   (from the package root, with the
package installed editable in the venv)
"""

import asyncio
import json
import sys

from fastmcp import Client

from x_thread_mcp.server import mcp

POST_URL = "https://x.com/shibanyan_1/status/2082663972772479395"
ARTICLE_URL = "https://x.com/addyosmani/status/2128026328871952420"


async def main() -> int:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print("TOOLS:", sorted(t.name for t in tools))

        print("\n== get_post(bad input) ==")
        r = await client.call_tool("get_post", {"url_or_id": "not a url"})
        print(json.dumps(r.data, ensure_ascii=False)[:400])

        print("\n== get_post(real post) ==")
        r = await client.call_tool("get_post", {"url_or_id": POST_URL})
        print(json.dumps(r.data, ensure_ascii=False)[:1200])

        print("\n== get_thread(real post) ==")
        r = await client.call_tool("get_thread", {"url_or_id": POST_URL})
        d = r.data
        if isinstance(d, dict) and "posts" in d:
            print(f"posts={len(d['posts'])} replies={len(d.get('replies', []))} "
                  f"quoted={len(d.get('quoted', []))} excluded={d.get('excluded')}")
        else:
            print(json.dumps(d, ensure_ascii=False)[:800])

        print("\n== get_article(article URL) ==")
        r = await client.call_tool("get_article", {"url_or_id": ARTICLE_URL})
        print(json.dumps(r.data, ensure_ascii=False)[:1200])

        print("\n== get_article(non-article post) ==")
        r = await client.call_tool("get_article", {"url_or_id": POST_URL})
        print(json.dumps(r.data, ensure_ascii=False)[:600])
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
