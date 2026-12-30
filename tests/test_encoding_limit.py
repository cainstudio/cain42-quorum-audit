"""A request encoded again and again must be refused quickly. Before, 4,000 characters took 25 seconds."""
import time
import pytest
from quorumaudit.engine import evaluate

ALLOW = {"default": "allow", "rules": [{"id": "d", "action": "delete", "resource": "vault/*", "effect": "deny"}]}

@pytest.mark.parametrize("field", ["action", "resource"])
def test_many_layers_are_refused_quickly(field):
    request = {"action": "read", "resource": "public/x", field: "public/%" + "25" * 2000 + "2f"}
    start = time.perf_counter()
    assert evaluate(ALLOW, request)["decision"] == "deny"
    assert time.perf_counter() - start < 2

@pytest.mark.parametrize("layers", range(12))
def test_no_number_of_layers_opens_a_closed_resource(layers):
    assert evaluate(ALLOW, {"action": "delete", "resource": "vault%" + "25" * layers + "2fx"})["decision"] == "deny"

@pytest.mark.parametrize("resource", ["public/x", "public/a%20b", "public/a%2520b", "public/100%"])
def test_ordinary_encoding_still_works(resource):
    assert evaluate(ALLOW, {"action": "read", "resource": resource})["decision"] == "allow"

def test_a_rule_encoded_again_and_again_denies_instead_of_crashing():
    rules = [{"id": "a", "action": "read", "resource": "public/%" + "25" * 20 + "2f", "effect": "allow"}]
    assert evaluate({"default": "allow", "rules": rules}, {"action": "read", "resource": "x"})["decision"] == "deny"
