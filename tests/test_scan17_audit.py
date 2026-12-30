"""Findings of the Scan 17 audit: accented look-alikes counted as two people, and another spelling of a resource got past a deny rule."""
import unicodedata
import pytest
from quorumaudit.engine import evaluate
PAY = {"rules": [{"id": "big", "action": "pay", "effect": "require_approval", "min_approvals": 2}]}
VAULT = {"default": "allow", "rules": [{"id": "v", "action": "delete", "resource": "vault/*", "effect": "deny"}]}
def ask(names, requester="zed", policy=PAY):
    return evaluate(policy, {"action": "pay", "requester": requester, "approvals": [{"actor": n, "decision": "approve"} for n in names]})["decision"]

@pytest.mark.parametrize("form", ["NFC", "NFD"])
@pytest.mark.parametrize("a,b", [("bob", "b\u00f3b"), ("eve", "\u0113ve"), ("eve", "\u1eb9ve"), ("bob", "b\u00f8b"), ("lukas", "\u0142ukas"), ("aesop", "\u00e6sop"),
                                 ("ana smith", "ana  smith"), ("ana-smith", "ana\u2010smith"), ("o'neil", "o\u2019neil"), ("jose", "Jos\u00e9")])
def test_one_person_in_two_spellings(a, b, form):
    b = unicodedata.normalize(form, b)
    assert ask([a, b]) == "require_approval" and ask([a, "ann"], requester=b) == "require_approval"

@pytest.mark.parametrize("a,b", [("ren\u00e9e", "bob"), ("\u0418\u0432\u0430\u043d", "\u041e\u043b\u044c\u0433\u0430"), ("\u0393\u03b9\u03ce\u03c1\u03b3\u03bf\u03c2", "bob"), ("\u0928\u0947\u0939\u093e", "\u0928\u0939\u093e")])
def test_two_people_are_two(a, b): assert ask([a, b]) == "allow"

def test_two_register_entries_that_look_the_same_are_refused():
    policy = {"approvers": {"Jose": ["clerk"], "Jos\u00e9": ["boss"]}, "rules": [{"action": "pay", "effect": "require_approval", "roles_any": ["boss"]}]}
    assert ask(["Jose"], policy=policy) == "deny"

@pytest.mark.parametrize("resource", ["./vault/s", "/vault/s", "Vault/s", "vault\\s", "vault//s", "x/../vault/s", "vault%2Fs", "vault%252Fs", "\uff56ault/s", "v\u00e1ult/s", " vault/s",
                                      "vault\u200b/s", "*", "va*", "[v]ault/s", "", ["vault/s"], None])
def test_another_spelling_of_a_closed_resource(resource): assert evaluate(VAULT, {"action": "delete", "resource": resource})["decision"] == "deny"

@pytest.mark.parametrize("request_", [{"action": a, "resource": "vault/s"} for a in ("Delete", "delete ", "d\u0435lete", "*", "")] + [{}, {"action": "delete"}, {"resource": "vault/s"}])
def test_another_spelling_of_a_closed_action(request_): assert evaluate(VAULT, request_)["decision"] == "deny"

def test_a_later_deny_is_not_hidden_and_an_allow_is_not_widened():
    policy = {"rules": [{"action": "*", "resource": "public/*", "effect": "allow"}, {"action": "*", "resource": "vault/*", "effect": "deny"}]}
    assert evaluate(policy, {"action": "read", "resource": "public/../vault/x"})["decision"] == "deny"
    assert evaluate(policy, {"action": "read", "resource": "Public/x"})["decision"] == "deny"

@pytest.mark.parametrize("resource", ["public/x", "vault2/s", "a/vault/s"])
def test_other_resources_stay_open(resource): assert evaluate(VAULT, {"action": "delete", "resource": resource})["decision"] == "allow"
