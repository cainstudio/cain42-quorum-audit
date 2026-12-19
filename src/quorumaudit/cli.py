from __future__ import annotations
import argparse, json
from .engine import load_policy, evaluate

def main(argv=None):
    p=argparse.ArgumentParser(prog='quorum-audit', description='CAIN-42 Quorum/Safe policy decision engine')
    sub=p.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('check'); c.add_argument('--policy',required=True); c.add_argument('--request',required=True,help='JSON or @file.json')
    a=p.parse_args(argv)
    req=a.request
    if req.startswith('@'): req=open(req[1:]).read()
    res=evaluate(load_policy(a.policy), json.loads(req))
    print(json.dumps(res,indent=2,ensure_ascii=False))
    return 0 if res['decision']=='allow' else 2
if __name__=='__main__': raise SystemExit(main())
