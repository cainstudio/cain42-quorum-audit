import json, threading, time, urllib.request
from quorumaudit.api import serve

def _post(url, body, token=None):
    headers={'Content-Type':'application/json'}
    if token: headers['Authorization']=f'Bearer {token}'
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=headers)
    return json.loads(urllib.request.urlopen(req).read())

def test_api():
    t=threading.Thread(target=serve,kwargs={'host':'127.0.0.1','port':8798,'token':'s'},daemon=True); t.start(); time.sleep(0.2)
    h=json.loads(urllib.request.urlopen('http://127.0.0.1:8798/health').read()); assert h['ok']
    sample={"portfolio_size":3,"portfolio_coverage":0.917,"single_winner_coverage":0.5,"layers":[{"name":"exec","role":"decision","n":5,"m":2,"correlation":0.05,"sample_size":24},{"name":"audit","role":"audit","n":3,"m":1,"correlation":0.02,"sample_size":24}]}
    r=_post('http://127.0.0.1:8798/evaluate/p06', sample, token='s'); assert r['verdict']=='SOUND'
