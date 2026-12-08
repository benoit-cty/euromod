"""End-to-end check of the shared MCP server over stdio, as a client would drive it.

Exercises every tool and a few bad inputs against the database you give it (read-only use,
plus one encode job per semantic search).

Run from the repo root:
    .venv/bin/python .scratch/shared-legislation-mcp/tools/mcp_smoke.py mcp-server/share/nomos_legislation_mcp.py "$NOMOS_DATABASE_URL"
"""
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

server_file, db_url = sys.argv[1], sys.argv[2]

async def call(session, name, args):
    res = await session.call_tool(name, args)
    text = res.content[0].text if res.content else ""
    if res.isError:
        return {"ERROR": text}
    return json.loads(text)

async def main():
    params = StdioServerParameters(command=sys.executable, args=[server_file], env={**os.environ, "NOMOS_DATABASE_URL": db_url})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            print("server:", init.serverInfo.name, "| instructions:", len(init.instructions or ""), "chars")
            tools = await s.list_tools()
            print("tools:", [t.name for t in tools.tools])
            ov = await call(s, "corpus_overview", {})
            print("overview:", [(c["country"], c["acts_of_legislation"], c["guidance_documents"], len(c["regions_with_acts"])) for c in ov["countries"]], "| semantic:", ov["meaning_based_search_available"])
            sr = await call(s, "search_legislation", {"query": "income tax rate schedule for Navarra residents", "country": "ES-NC", "as_of": "2025-07-01", "limit": 3})
            print("search NC:", sr.get("mode_used"), sr.get("result_count"), sr.get("warning"))
            for h in sr["results"]:
                print("   ", h["citation"][:70], "|", h["act"][:50], "|", h["valid_from"], "->", h["valid_to"], "|", h["text_is"], "|", h["matched_by"])
            first = sr["results"][0]["chunk_id"]
            rp = await call(s, "read_provision", {"chunk_id": first})
            print("read:", rp["citation"][:60], "| chars", rp["total_characters"], "| truncated", rp["truncated"], "| langs", rp["languages_available"], "| versions", len(rp["versions_held"]))
            rp2 = await call(s, "read_provision", {"chunk_id": first, "as_of": "1990-01-01"})
            print("read as_of 1990:", str(rp2)[:170])
            ch = await call(s, "get_legislation_chunk", {"chunk_id": first})
            print("chunk:", ch["citation"][:60], ch["char_start"], ch["char_end"])
            fa = await call(s, "find_acts", {"title_contains": "Training Fund", "country": "IE"})
            print("find_acts:", [(a["title"], a["act_id"], a["provisions_held"]) for a in fa["acts"]])
            ft = await call(s, "search_legislation", {"query": "rent tax credit", "country": "IE", "mode": "full_text", "limit": 2})
            print("full_text IE:", ft["mode_used"], ft["result_count"], [h["citation"][:50] for h in ft["results"]])
            for bad in ({"query": "x", "country": "ZZ"}, {"query": "x", "as_of": "2025/07/01"}, {"query": " "}):
                e = await call(s, "search_legislation", bad)
                print("bad input ->", str(e)[:150])
            e = await call(s, "get_legislation_chunk", {"chunk_id": "nope"})
            print("bad chunk ->", str(e)[:120])

asyncio.run(main())
