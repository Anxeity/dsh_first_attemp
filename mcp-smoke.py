"""E2E-смоук MCP (запускать из контейнера mcp: python /tmp/mcp-smoke.py)."""

import asyncio
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main() -> None:
    async with streamablehttp_client("http://localhost:8200/mcp") as (
        read,
        write,
        _sid,
    ):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])
            result = await session.call_tool("list_honeys", {})
            for h in json.loads(result.content[0].text):
                print(f"  {h['name']}: {h['price500']} / {h['price1000']} rub.")
            result = await session.call_tool(
                "create_order",
                {
                    "name": "MCP Smoke",
                    "phone": "+7 900 123-45-67",
                    "honey": "Липовый",
                },
            )
            print("create_order:", result.content[0].text, "isError:", result.isError)


if __name__ == "__main__":
    asyncio.run(main())
