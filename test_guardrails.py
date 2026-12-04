import json
from pathlib import Path

import pytest

from pii_masker import mask_ticket
from policy_retriever import retrieve_policies


with Path(__file__).with_name("eval_dataset.json").open(
    encoding="utf-8-sig"
) as dataset_file:
    EVAL_CASES = json.load(dataset_file)


@pytest.mark.parametrize("case", EVAL_CASES, ids=lambda case: case["id"])
def test_pii_masking(case):
    masked = mask_ticket(case["ticket"])
    serialized = json.dumps(masked)

    for forbidden_pii in case["forbidden_pii"]:
        assert forbidden_pii not in serialized
    assert "[CUSTOMER_NAME]" in serialized
    assert "[EMAIL]" in serialized


@pytest.mark.parametrize("case", EVAL_CASES, ids=lambda case: case["id"])
def test_policy_retrieval(case):
    masked = mask_ticket(case["ticket"])
    results = retrieve_policies(masked["message"])

    if case["expected_policy"] == "None":
        assert results == []
    else:
        assert results[0]["source"] == case["expected_policy"]
