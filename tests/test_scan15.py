"""Attacks found while preparing Scan 15."""
import pytest
from quorumaudit.engine import evaluate

def ask(actors, need=2, **request):
    policy = {"default": "deny", "rules": [{"id": "r", "action": "pay", "effect": "require", "min_approvals": need}]}
    return evaluate(policy, {"action": "pay", "approvals": [{"actor": a, "decision": "approve"} for a in actors], **request})["decision"]

@pytest.mark.parametrize("twin", ["bob\u200b", "\u2060bob", "\uff42ob", "bo\u00adb"])
def test_one_name_in_two_spellings_counts_once(twin):
    assert ask(["bob", twin]) == "require_approval"

def test_the_requester_does_not_count():
    assert ask(["bob", "eve"], requester="Bob") == "require_approval"
    assert ask(["bob", "eve"], requester="ann") == "allow"

@pytest.mark.parametrize("need", [0, -1])
def test_a_rule_that_needs_nobody_is_refused(need):
    assert ask([], need) == "deny"
