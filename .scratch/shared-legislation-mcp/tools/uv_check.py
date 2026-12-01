"""Start the server the way a colleague does (uv run on a lone copy of the file) and run one search.

Copy the .py file to an empty folder first, then:
    .venv/bin/python .scratch/shared-legislation-mcp/tools/uv_check.py /path/to/copy/nomos_legislation_mcp.py "$NOMOS_DATABASE_URL"
"""
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV",)}
    env["NOMOS_DATABASE_URL"] = sys.argv[2]
    p = StdioServerParameters(command="uv", args=["run", sys.argv[1]], env=env, cwd=os.path.dirname(sys.argv[1]))
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            res = await s.call_tool("search_legislation", {"query": "employer contribution to the national training fund levy", "country": "IE", "limit": 2})
            d = json.loads(res.content[0].text)
            print("started with `uv run`, tools:", len(tools.tools), "| mode:", d["mode_used"], "| hits:", [(h["citation"], h["valid_from"]) for h in d["results"]])
asyncio.run(main())
