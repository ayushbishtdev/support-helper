import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI


PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY must be set in the environment or .env file.")

OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
client = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1",
)


def triage_ticket(masked_ticket: dict[str, Any]) -> dict[str, Any]:
    """Classify a masked support ticket and draft a human-reviewed reply."""
    ticket_json = json.dumps(masked_ticket, default=str)
    print(ticket_json)

    response = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        max_tokens=300,
        messages=[
            {
                "role": "system",
                "content": (
                    "Act as a Vasant Retail customer support specialist. Draft a "
                    "polite, concise reply for human review; the reply must never "
                    "be auto-sent. Respond with a JSON object containing exactly "
                    'these three keys: "ai_category" (one of Billing, Login, '
                    'Refund, Shipping, General), "priority" (one of High, Medium, '
                    'Low), and "draft_reply" (addressed to [CUSTOMER_NAME] and '
                    "signed by Vasant Retail Support). Do not include any other "
                    "keys or prose outside the JSON object."
                ),
            },
            {
                "role": "user",
                "content": f"Triage this ticket:\n{ticket_json}",
            },
        ],
    )

    if not response.choices:
        raise ValueError("The model returned no response choices.")

    content = response.choices[0].message.content
    if content is None:
        raise ValueError("The model returned an empty response.")

    json_content = re.sub(r"```(?:json)?", "", content, flags=re.IGNORECASE).strip()
    try:
        result = json.loads(json_content)
    except json.JSONDecodeError as error:
        raise ValueError("The model response was not valid JSON.") from error

    expected_keys = {"ai_category", "priority", "draft_reply"}
    if not isinstance(result, dict) or set(result) != expected_keys:
        raise ValueError("The model response did not contain exactly the required keys.")
    if not isinstance(result["ai_category"], str) or result["ai_category"] not in {
        "Billing",
        "Login",
        "Refund",
        "Shipping",
        "General",
    }:
        raise ValueError("The model returned an unsupported ticket category.")
    if not isinstance(result["priority"], str) or result["priority"] not in {
        "High",
        "Medium",
        "Low",
    }:
        raise ValueError("The model returned an unsupported priority.")
    if not isinstance(result["draft_reply"], str):
        raise ValueError("The model returned an invalid draft reply.")

    return result
