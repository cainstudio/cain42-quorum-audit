from quorumaudit.p06_rules import evaluate_quorum_law

def test_many_layers():
    sample={"portfolio_size":3,"portfolio_coverage":0.917,"single_winner_coverage":0.5,"layers":[{"name":f"l{i}","role":"decision" if i%2==0 else "audit","n":5,"m":2,"correlation":0.01,"sample_size":24} for i in range(100)]}
    r=evaluate_quorum_law(sample)
    assert r['verdict'] in ('SOUND','UNSOUND')
