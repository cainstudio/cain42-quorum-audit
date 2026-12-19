from __future__ import annotations
import json, fnmatch
from pathlib import Path
from typing import Any

def load_policy(path): return json.loads(Path(path).read_text())

def evaluate(policy:dict, request:dict) -> dict:
    action=request.get('action','')
    resource=request.get('resource','*')
    amount=float(request.get('amount',0) or 0)
    approvals=request.get('approvals',[]) or []
    # normalize approvals
    valid=[a for a in approvals if a.get('decision')=='approve']
    for rule in policy.get('rules',[]):
        if not fnmatch.fnmatch(action, rule.get('action','*')): continue
        if not fnmatch.fnmatch(resource, rule.get('resource','*')): continue
        min_amt=rule.get('amount_gte')
        max_amt=rule.get('amount_lte')
        if min_amt is not None and amount < float(min_amt): continue
        if max_amt is not None and amount > float(max_amt): continue
        roles=rule.get('roles_any')
        if roles:
            valid=[a for a in valid if a.get('role') in roles]
        need=int(rule.get('min_approvals',1))
        if rule.get('effect')=='allow':
            return {'decision':'allow','rule_id':rule.get('id'),'reason':rule.get('reason','allowed by rule'),'approvals_valid':len(valid),'approvals_needed':0}
        if rule.get('effect')=='deny':
            return {'decision':'deny','rule_id':rule.get('id'),'reason':rule.get('reason','denied by rule'),'approvals_valid':len(valid),'approvals_needed':need}
        # require approvals
        if len(valid) >= need:
            return {'decision':'allow','rule_id':rule.get('id'),'reason':f"approved ({len(valid)}/{need})",'approvals_valid':len(valid),'approvals_needed':need}
        return {'decision':'require_approval','rule_id':rule.get('id'),'reason':f"needs {need} approval(s), has {len(valid)}",'approvals_valid':len(valid),'approvals_needed':need}
    return {'decision':policy.get('default','deny'),'rule_id':None,'reason':'no matching rule; default applied','approvals_valid':len(valid),'approvals_needed':0}
