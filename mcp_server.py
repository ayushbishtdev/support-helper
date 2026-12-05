import json
import sys
from contextlib import redirect_stdout

from mcp.server.mcpserver import MCPServer

from ai_service import triage_ticket
from pii_masker import mask_ticket
from policy_retriever import retrieve_policies


mcp = MCPServer("Support Helper")


@mcp.tool()
def search_retail_policies(query: str) -> str:
    """Search retail policy sections relevant to the supplied query."""
    results = retrieve_policies(query)
    return json.dumps(results, ensure_ascii=False, indent=2)


@mcp.tool()
def mask_customer_text(customer_name: str, email: str, message: str) -> str:
    """Mask customer-identifying information in the supplied text."""
    ticket = {
        "customer_name": customer_name,
        "email": email,
        "message": message,
    }
    masked = mask_ticket(ticket)
    return json.dumps(masked, ensure_ascii=False, indent=2)


@mcp.tool()
def triage_support_ticket(
    ticket_id: int,
    customer_name: str,
    email: str,
    category: str,
    message: str,
) -> str:
    """Mask a support ticket, retrieve relevant policies, and triage it."""
    ticket = {
        "ticket_id": ticket_id,
        "customer_name": customer_name,
        "email": email,
        "category": category,
        "message": message,
    }
    masked = mask_ticket(ticket)
    policies = retrieve_policies(masked["message"])
    with redirect_stdout(sys.stderr):
        result = triage_ticket(masked, policies)
    return json.dumps(
        {"masked_ticket": masked, "triage": result},
        ensure_ascii=False,
        indent=2,
    )


if __name__ == "__main__":
    mcp.run()
