"""Each case was accepted before 28 December 2026."""
import json
import pytest
from quorumaudit.engine import evaluate

POLICY = {'default': 'deny', 'rules': [
    {'id': 'small', 'action': 'pay', 'amount_lte': 100, 'effect': 'allow'},
    {'id': 'big', 'action': 'pay', 'amount_gte': 100, 'min_approvals': 2, 'roles_any': ['cfo', 'admin'], 'effect': 'require_approval'}]}
yes = lambda actor, role='cfo': {'actor': actor, 'role': role, 'decision': 'approve'}
decide = lambda **r: evaluate(POLICY, {'action': 'pay', **r})['decision']

@pytest.mark.parametrize('amount', [float('nan'), 'nan', float('inf'), '-inf', 'many', [5], True, 10**400])
def test_an_amount_that_is_not_a_finite_number_is_denied(amount):
    assert decide(amount=amount) == 'deny'

def test_nan_from_json_is_denied():
    assert evaluate(POLICY, json.loads('{"action": "pay", "amount": NaN}'))['decision'] == 'deny'

@pytest.mark.parametrize('approvals', [[yes('a')] * 2, [yes('a'), yes('a', 'admin')], [yes('a'), yes(' A ')], [yes(''), yes(None)], [{'role': 'cfo', 'decision': 'approve'}] * 2, [yes('a'), 'b']])
def test_one_person_is_one_approval(approvals):
    assert decide(amount=500, approvals=approvals) == 'require_approval'

def test_someone_who_also_rejects_does_not_count():
    assert decide(amount=500, approvals=[yes('a'), yes('b'), {'actor': 'b', 'role': 'cfo', 'decision': 'reject'}]) == 'require_approval'

def test_two_people_and_ordinary_amounts_still_work():
    assert decide(amount=500, approvals=[yes('a'), yes('b')]) == 'allow'
    assert [decide(amount=x) for x in (5, '5', 0, None)] == ['allow'] * 4
