"""Findings of the Scan 15 audit."""
import pytest
from quorumaudit.engine import evaluate
yes=lambda *names, role="cfo": [{"actor":n,"role":role,"decision":"approve"} for n in names]
def ask(rule, approvals, **policy): return evaluate({"rules":[{"action":"pay","effect":"require_approval",**rule}],**policy},{"action":"pay","requester":"zed","approvals":approvals})["decision"]

@pytest.mark.parametrize("need",[1.9,True,"1",None,2.0])
def test_min_approvals_must_be_a_whole_number(need): assert ask({"min_approvals":need},yes("ann","bob","cy"))=="deny"

def test_look_alike_name_is_not_a_second_person(): assert ask({"min_approvals":2},yes("alice","\u0430lice"))=="require_approval"

def test_roles_come_from_the_register():
    register={"Ann":["cfo"],"bob":["clerk"]}; rule={"min_approvals":1,"roles_any":["cfo"]}
    assert ask(rule,yes("bob"),approvers=register)=="require_approval"
    assert ask(rule,yes("stranger"),approvers=register)=="require_approval"
    assert ask(rule,yes("ann",role="anything"),approvers=register)=="allow"
