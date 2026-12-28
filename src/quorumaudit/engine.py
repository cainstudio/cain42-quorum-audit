from __future__ import annotations
import json, fnmatch, math, unicodedata
from pathlib import Path
from typing import Any

def load_policy(path): return json.loads(Path(path).read_text())

def _number(value) -> float:
    """A finite number, or ValueError. NaN would pass every limit, because each comparison with it is false."""
    if isinstance(value, bool): raise ValueError('not a number')
    try: number = float(value)
    except (TypeError, OverflowError) as error: raise ValueError('not a number') from error
    if not math.isfinite(number): raise ValueError('not a finite number')
    return number

def _name(value) -> str:
    """One spelling per name: compatibility forms joined, invisible characters, outer spaces and case removed. Look-alike letters of other alphabets stay different."""
    if not isinstance(value, str): return ''
    return ''.join(c for c in unicodedata.normalize('NFKC', value) if unicodedata.category(c) not in ('Cf', 'Cc')).strip().casefold()

def _approvals(approvals) -> dict:
    """Name -> roles. One person is one approval; without a name, or with a rejection by the same person, there is none."""
    people, rejected = {}, set()
    for a in approvals if isinstance(approvals, list) else []:
        name = _name(a.get('actor')) if isinstance(a, dict) else ''
        if not name: continue
        if a.get('decision') == 'approve': people.setdefault(name, set()).add(a.get('role') if isinstance(a.get('role'), str) else None)
        else: rejected.add(name)
    return {n: r for n, r in people.items() if n not in rejected}

def evaluate(policy:dict, request:dict) -> dict:
    action=request.get('action','')
    resource=request.get('resource','*')
    valid=_approvals(request.get('approvals'))
    valid.pop(_name(request.get('requester')), None)          # nobody approves their own request
    refused=lambda why: {'decision':'deny','rule_id':None,'reason':why,'approvals_valid':len(valid),'approvals_needed':0}
    try: amount=_number(0 if request.get('amount') in (None,'') else request['amount'])
    except ValueError: return refused('amount is not a finite number')
    for rule in policy.get('rules',[]):
        if not fnmatch.fnmatch(action, rule.get('action','*')): continue
        if not fnmatch.fnmatch(resource, rule.get('resource','*')): continue
        min_amt=rule.get('amount_gte')
        max_amt=rule.get('amount_lte')
        try:
            if min_amt is not None and amount < _number(min_amt): continue
            if max_amt is not None and amount > _number(max_amt): continue
        except ValueError: return refused('a limit in the policy is not a finite number')
        roles=rule.get('roles_any')
        if roles:
            valid={n: r for n, r in valid.items() if r & set(roles)}
        need=int(rule.get('min_approvals',1))
        if rule.get('effect')=='allow':
            return {'decision':'allow','rule_id':rule.get('id'),'reason':rule.get('reason','allowed by rule'),'approvals_valid':len(valid),'approvals_needed':0}
        if rule.get('effect')=='deny':
            return {'decision':'deny','rule_id':rule.get('id'),'reason':rule.get('reason','denied by rule'),'approvals_valid':len(valid),'approvals_needed':need}
        # require approvals
        if need < 1: return refused('a rule that requires approvals must ask for at least one')
        if len(valid) >= need:
            return {'decision':'allow','rule_id':rule.get('id'),'reason':f"approved ({len(valid)}/{need})",'approvals_valid':len(valid),'approvals_needed':need}
        return {'decision':'require_approval','rule_id':rule.get('id'),'reason':f"needs {need} approval(s), has {len(valid)}",'approvals_valid':len(valid),'approvals_needed':need}
    return {'decision':policy.get('default','deny'),'rule_id':None,'reason':'no matching rule; default applied','approvals_valid':len(valid),'approvals_needed':0}
