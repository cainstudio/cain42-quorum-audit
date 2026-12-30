"""Findings of the Scan 18 audit: invisible control characters (U+001C..U+001F, U+0085) made one person count as two approvers."""
import pytest
from quorumaudit.engine import evaluate

PAY = {"rules": [{"id": "big", "action": "pay", "effect": "require_approval", "min_approvals": 2}]}
CONTROLS = ["\u001c", "\u001d", "\u001e", "\u001f", "\u0085"]

def ask(approvals, requester="zed"):
    return evaluate(PAY, {"action": "pay", "requester": requester,
                          "approvals": [{"actor": a, "decision": "approve"} for a in approvals]})["decision"]

@pytest.mark.parametrize("ctl", CONTROLS)
def test_one_person_with_an_invisible_control_is_not_two(ctl):
    assert ask(["bob", f"b{ctl}ob"]) == "require_approval"

@pytest.mark.parametrize("ctl", CONTROLS)
def test_requester_cannot_approve_with_an_invisible_control(ctl):
    assert ask([f"b{ctl}ob", "ann"], requester="bob") == "require_approval"

@pytest.mark.parametrize("ctl", ["\u0001", "\u0008", "\u001b", "\u0000", "\u007f"])
def test_other_controls_were_already_one_person(ctl):
    assert ask(["bob", f"b{ctl}ob"]) == "require_approval"

def test_two_real_people_still_approve():
    assert ask(["ann", "bob"]) == "allow"

def test_a_visible_space_is_still_a_different_person():
    """A real, visible space inside a name makes a distinct name: 'bob' and 'b ob' are two people."""
    assert ask(["bob", "b ob"]) == "allow"
