"""Findings of the Scan 16 audit: one person under two look-alike spellings."""
import pytest
from quorumaudit.engine import evaluate
RULE = {"id": "big", "action": "pay", "effect": "require_approval", "min_approvals": 2}
def ask(approvals, requester="zed"):
    return evaluate({"rules": [RULE]}, {"action": "pay", "requester": requester,
                                        "approvals": [{"actor": a, "decision": "approve"} for a in approvals]})["decision"]

@pytest.mark.parametrize("twin", ["bob\ufe0f", "bob\u3164", "b\u043eb", "BOB\u200b", "b\u0585b"])
def test_one_person_is_not_two(twin): assert ask(["bob", twin]) == "require_approval"

@pytest.mark.parametrize("twin", ["al\u0131ce", "\u0251lice", "alic\u0435"])
def test_look_alike_second_approver(twin): assert ask(["alice", twin]) == "require_approval"

@pytest.mark.parametrize("disguise", ["zed\ufe0f", "z\u0435d", "ZED\u200b"])
def test_requester_cannot_approve_in_disguise(disguise): assert ask([disguise, "ann"]) == "require_approval"

def test_rejection_cannot_be_evaded():
    r = evaluate({"rules": [RULE]}, {"action": "pay", "requester": "zed", "approvals": [
        {"actor": "ann", "decision": "approve"}, {"actor": "bob", "decision": "approve"},
        {"actor": "b\u043eb", "decision": "reject"}]})
    assert r["decision"] == "require_approval"

def test_two_real_people_still_approve(): assert ask(["ann", "bob"]) == "allow"

def test_the_table_is_not_complete():
    """Stated, not hidden: a letter that imitates ASCII but is in no table and is not named after it still passes."""
    assert ask(["bob", "b\u1d0fb"]) == "allow"      # U+1D0F LATIN LETTER SMALL CAPITAL O
