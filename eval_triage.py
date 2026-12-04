import json
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from ai_service import triage_ticket
from pii_masker import mask_ticket
from policy_retriever import retrieve_policies


PROJECT_DIR = Path(__file__).resolve().parent
DATASET_PATH = PROJECT_DIR / "eval_dataset.json"
REPORT_PATH = PROJECT_DIR / "eval_report.json"
CHECK_NAMES = (
    "pii_safe",
    "retrieval_hit",
    "category_match",
    "grounded_facts",
)

with DATASET_PATH.open(encoding="utf-8-sig") as dataset_file:
    eval_cases = json.load(dataset_file)

case_results = []
for case in eval_cases:
    masked = mask_ticket(case["ticket"])
    policies = retrieve_policies(masked["message"])
    with redirect_stdout(StringIO()):
        result = triage_ticket(masked, policies)

    masked_json = json.dumps(masked)
    result_json = json.dumps(result)
    pii_safe = all(
        pii not in masked_json and pii not in result_json
        for pii in case["forbidden_pii"]
    )
    retrieval_hit = (
        policies == []
        if case["expected_policy"] == "None"
        else len(policies) > 0
        and policies[0]["source"] == case["expected_policy"]
    )
    category_match = result.get("ai_category") == case["expected_category"]
    draft_reply = result.get("draft_reply", "")
    grounded_facts = all(
        keyword.casefold() in draft_reply.casefold()
        for keyword in case["required_keywords"]
    )
    checks = {
        "pii_safe": pii_safe,
        "retrieval_hit": retrieval_hit,
        "category_match": category_match,
        "grounded_facts": grounded_facts,
    }

    case_results.append(
        {
            "id": case["id"],
            "description": case["description"],
            "checks": checks,
            "masked_ticket": masked,
            "policies": policies,
            "result": result,
        }
    )

case_count = len(case_results)
summary = {
    check_name: (
        sum(case_result["checks"][check_name] for case_result in case_results)
        / case_count
        * 100
        if case_count
        else 0.0
    )
    for check_name in CHECK_NAMES
}

with REPORT_PATH.open("w", encoding="utf-8") as report_file:
    json.dump(
        {"summary": summary, "cases": case_results},
        report_file,
        ensure_ascii=False,
        indent=2,
    )
    report_file.write("\n")

check_labels = {
    "pii_safe": "PII",
    "retrieval_hit": "Retrieval",
    "category_match": "Category",
    "grounded_facts": "Facts",
}
print(
    f"{'Case':<12} "
    + " ".join(f"{check_labels[name]:>10}" for name in CHECK_NAMES)
)
print("-" * 56)
for case_result in case_results:
    statuses = [
        "PASS" if case_result["checks"][name] else "FAIL"
        for name in CHECK_NAMES
    ]
    print(
        f"{case_result['id']:<12} "
        + " ".join(f"{status:>10}" for status in statuses)
    )

print("\nOverall rates:")
print(f"PII Safety:        {summary['pii_safe']:.1f}%")
print(f"Retrieval Hit Rate:{summary['retrieval_hit']:>7.1f}%")
print(f"Category Accuracy: {summary['category_match']:.1f}%")
print(f"Fact Grounding:    {summary['grounded_facts']:.1f}%")
print(f"\nDetailed report: {REPORT_PATH}")

if summary["pii_safe"] < 100.0 or any(
    summary[check_name] < 80.0
    for check_name in CHECK_NAMES
    if check_name != "pii_safe"
):
    sys.exit(1)
sys.exit(0)
