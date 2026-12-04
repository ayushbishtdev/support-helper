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

_SYSTEM_PROMPT = (
    "Act as a Vasant Retail customer support specialist. Draft a polite, concise "
    "reply for human review; the reply must never be auto-sent. Use the supplied "
    "retrieved_policies when they contain a section relevant to the ticket's issue. "
    "For a relevant policy, directly apply and state its exact rules, timelines, "
    "fees, and customer action steps. Do not invent, omit, or alter policy details. "
    "For example, for a relevant damaged-item policy, request photos of the outer "
    "packaging and item within 48 hours of delivery, and confirm free reverse pickup "
    "within 2 business days. Cite the matching policy's source and section heading "
    "in policy_used. Use a specialist policy-verification fallback only if "
    "retrieved_policies is empty or every supplied section is clearly unrelated to "
    "the ticket's issue; in that case, do not assert unverified policy details and "
    'set policy_used to exactly "None - Escalate for Policy Check". '
    "Respond with a JSON object containing exactly these four required string keys: "
    '"ai_category" (one of Billing, Login, Refund, Shipping, General), "priority" '
    '(one of High, Medium, Low), "draft_reply" (addressed to [CUSTOMER_NAME] and '
    "signed by Vasant Retail Support), and \"policy_used\". Do not include any "
    "other keys or prose outside the JSON object."
)


def triage_ticket(
    masked_ticket: dict[str, Any],
    retrieved_policies: list[dict] | None = None,
) -> dict[str, Any]:
    """Classify a masked support ticket and draft a human-reviewed reply."""
    audit_json = json.dumps(
        {
            "masked_ticket": masked_ticket,
            "retrieved_policies": retrieved_policies,
        },
        default=str,
    )
    print(audit_json)

    response = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        max_tokens=1200,
        messages=[
            {
                "role": "system",
                "content": _SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": f"Triage this ticket using the supplied policies:\n{audit_json}",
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

    expected_keys = {"ai_category", "priority", "draft_reply", "policy_used"}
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
    if not isinstance(result["policy_used"], str):
        raise ValueError("The model returned an invalid policy citation.")

    return result

