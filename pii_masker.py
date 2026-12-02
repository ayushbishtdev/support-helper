import re
from typing import Any


EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
INDIAN_PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")


def mask_ticket(ticket: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a ticket with customer name, email, and phone masked."""
    masked_ticket = ticket.copy()
    customer_name = ticket.get("customer_name")

    masked_ticket["customer_name"] = "[CUSTOMER_NAME]"
    masked_ticket["email"] = "[EMAIL]"

    message = masked_ticket.get("message")
    if isinstance(message, str):
        message = EMAIL_PATTERN.sub("[EMAIL]", message)
        message = INDIAN_PHONE_PATTERN.sub("[PHONE]", message)
        if isinstance(customer_name, str) and customer_name.strip():
            message = re.sub(
                re.escape(customer_name),
                "[CUSTOMER_NAME]",
                message,
                flags=re.IGNORECASE,
            )
        masked_ticket["message"] = message

    return masked_ticket
