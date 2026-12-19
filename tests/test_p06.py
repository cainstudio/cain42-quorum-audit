from quorumaudit.p06_rules import evaluate_quorum_law

def good():
    return {"portfolio_size":3,"portfolio_coverage":0.917,"single_winner_coverage":0.5,
            "layers":[{"name":"exec","role":"decision","n":5,"m":2,"correlation":0.05,"sample_size":24},
                      {"name":"audit","role":"audit","n":3,"m":1,"correlation":0.02,"sample_size":24}]}

def test_sound():
    r=evaluate_quorum_law(good())
    assert r['verdict']=='SOUND'

def test_unsound_when_n_le_2m():
    s=good(); s['layers'][0]['n']=4; s['layers'][0]['m']=2
    r=evaluate_quorum_law(s)
    assert r['verdict']=='UNSOUND'

def test_bad_input():
    assert evaluate_quorum_law([])['verdict']=='ERROR'

def test_unsound_low_coverage():
    s=good(); s['portfolio_coverage']=0.5
    r=evaluate_quorum_law(s); assert r['verdict']=='UNSOUND'
