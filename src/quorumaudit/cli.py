from __future__ import annotations
import argparse, json
from .engine import load_policy, evaluate

def main(argv=None):
    p=argparse.ArgumentParser(prog='quorum-audit', description='CAIN-42 Quorum/Safe policy decision engine')
    sub=p.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('check'); c.add_argument('--policy',required=True); c.add_argument('--request',required=True,help='JSON or @file.json')
    e=sub.add_parser('evaluate-p06'); e.add_argument('sample')
    sv=sub.add_parser('serve'); sv.add_argument('--host',default='127.0.0.1'); sv.add_argument('--port',type=int,default=8789); sv.add_argument('--token')
    a=p.parse_args(argv)
    if a.cmd=='serve':
        from .api import serve
        print(json.dumps({'ok':True,'host':a.host,'port':a.port}))
        serve(host=a.host, port=a.port, token=a.token); return 0
    if a.cmd=='evaluate-p06':
        from .p06_rules import evaluate_quorum_law
        sample=json.loads(open(a.sample).read())
        res=evaluate_quorum_law(sample)
        print(json.dumps(res,indent=2,ensure_ascii=False))
        return 0 if res['verdict']=='SOUND' else 2
    req=a.request
    if req.startswith('@'): req=open(req[1:]).read()
    res=evaluate(load_policy(a.policy), json.loads(req))
    print(json.dumps(res,indent=2,ensure_ascii=False))
    return 0 if res['decision']=='allow' else 2
if __name__=='__main__': raise SystemExit(main())
