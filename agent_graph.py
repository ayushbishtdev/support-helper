from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from ai_service import triage_ticket
from pii_masker import mask_ticket
from policy_retriever import retrieve_policies


class SupportAgentState(TypedDict):
    raw_ticket: dict
    masked_ticket: dict
    retrieved_policies: list[dict]
    route_taken: str
    triage_result: dict
    needs_human_approval: bool


def mask_pii_node(state: SupportAgentState) -> dict:
    masked = mask_ticket(state["raw_ticket"])
    return {"masked_ticket": masked}


def retrieve_sop_node(state: SupportAgentState) -> dict:
    policies = retrieve_policies(state["masked_ticket"]["message"])
    return {"retrieved_policies": policies}


def draft_ai_reply_node(state: SupportAgentState) -> dict:
    result = triage_ticket(
        state["masked_ticket"],
        state["retrieved_policies"],
    )
    return {
        "triage_result": result,
        "route_taken": "ai_draft_for_review",
        "needs_human_approval": True,
    }


def escalate_human_node(state: SupportAgentState) -> dict:
    fallback = {
        "ai_category": state["masked_ticket"].get("category", "General"),
        "priority": "High",
        "policy_used": "None - Escalate for Policy Check",
        "draft_reply": (
            "Dear [CUSTOMER_NAME],\n\n"
            "Thank you for contacting Vasant Retail. Your inquiry requires "
            "specialist policy review and has been routed to our senior "
            "support team.\n\n"
            "Best regards,\n"
            "Vasant Retail Support"
        ),
    }
    return {
        "triage_result": fallback,
        "route_taken": "direct_human_escalation",
        "needs_human_approval": True,
    }


def route_after_retrieval(
    state: SupportAgentState,
) -> Literal["draft_ai_reply", "escalate_human"]:
    if not state["retrieved_policies"]:
        return "escalate_human"
    return "draft_ai_reply"


graph = StateGraph(SupportAgentState)
graph.add_node("mask_pii", mask_pii_node)
graph.add_node("retrieve_sop", retrieve_sop_node)
graph.add_node("draft_ai_reply", draft_ai_reply_node)
graph.add_node("escalate_human", escalate_human_node)
graph.add_edge(START, "mask_pii")
graph.add_edge("mask_pii", "retrieve_sop")
graph.add_conditional_edges("retrieve_sop", route_after_retrieval)
graph.add_edge("draft_ai_reply", END)
graph.add_edge("escalate_human", END)

support_agent = graph.compile()


def run_support_agent(ticket: dict) -> dict:
    return support_agent.invoke({"raw_ticket": ticket})
