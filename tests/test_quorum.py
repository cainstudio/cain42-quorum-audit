from quorumaudit.engine import evaluate

def test_quorum_needs_approval_then_allows():
    policy={'default':'deny','rules':[{'id':'pay','action':'payment','amount_gte':100,'min_approvals':2,'roles_any':['finance','admin'],'effect':'require_approval','reason':'large payment'}]}
    req={'action':'payment','amount':500,'approvals':[{'actor':'a','role':'finance','decision':'approve'}]}
    r=evaluate(policy,req); assert r['decision']=='require_approval'
    req['approvals'].append({'actor':'b','role':'admin','decision':'approve'})
    r=evaluate(policy,req); assert r['decision']=='allow'
