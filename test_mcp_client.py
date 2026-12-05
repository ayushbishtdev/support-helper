import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["mcp_server.py"],
    )
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools_resp = await session.list_tools()
            print([tool.name for tool in tools_resp.tools])

            res1 = await session.call_tool(
                "search_retail_policies",
                {"query": "damaged item refund"},
            )
            print(res1.content[0].text)

            res2 = await session.call_tool(
                "triage_support_ticket",
                {
                    "ticket_id": 910,
                    "customer_name": "Ananya Sharma",
                    "email": "ananya.s@example.com",
                    "category": "Refund",
                    "message": (
                        "My blender arrived cracked. Call 9876501234 "
                        "to arrange pickup."
                    ),
                },
            )
            result_text = res2.content[0].text
            result = json.loads(result_text)
            masked_ticket = result["masked_ticket"]
            assert masked_ticket["customer_name"] == "[CUSTOMER_NAME]"
            assert masked_ticket["email"] == "[EMAIL]"
            assert "9876501234" not in masked_ticket["message"]
            print(result_text)


if __name__ == "__main__":
    asyncio.run(main())
