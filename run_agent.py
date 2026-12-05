import json

from agent_graph import run_support_agent


tickets = [
    {
        "ticket_id": 920,
        "customer_name": "Priya Nair",
        "email": "priya.nair@example.com",
        "category": "Refund",
        "status": "open",
        "message": (
            "Order #VR-7741 arrived with a cracked screen. "
            "Call 9876512345 for pickup."
        ),
    },
    {
        "ticket_id": 921,
        "customer_name": "Arjun Mehta",
        "email": "arjun.m@example.com",
        "category": "General",
        "status": "open",
        "message": (
            "Do you offer B2B GST invoicing and 30% corporate bulk "
            "discounts on 400 laptops?"
        ),
    },
]

for ticket in tickets:
    result = run_support_agent(ticket)
    summary = {
        "ticket_id": ticket["ticket_id"],
        "route_taken": result["route_taken"],
        "needs_human_approval": result["needs_human_approval"],
        "masked_ticket": result["masked_ticket"],
        "triage_result": result["triage_result"],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
