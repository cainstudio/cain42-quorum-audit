from __future__ import annotations
import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
from .p06_rules import evaluate_quorum_law
from .engine import load_policy, evaluate

def serve(host='127.0.0.1', port=8789, token: str|None=None):
    token = token or os.environ.get('CAIN_QUORUM_TOKEN')
    class H(BaseHTTPRequestHandler):
        def _auth(self):
            if not token: return True
            return self.headers.get('Authorization') == f'Bearer {token}'
        def _json(self, code, obj):
            b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
        def _body(self):
            n=int(self.headers.get('Content-Length','0')); return json.loads(self.rfile.read(n) or b'{}')
        def do_GET(self):
            if urlparse(self.path).path=='/health': return self._json(200,{'ok':True,'service':'cain42-quorum-audit','version':'1.1.0'})
            return self._json(404,{'error':'not found'})
        def do_POST(self):
            if not self._auth(): return self._json(401,{'error':'unauthorized'})
            try: body=self._body()
            except Exception: return self._json(400,{'error':'invalid json'})
            p=urlparse(self.path).path
            if p=='/evaluate/p06':
                return self._json(200, evaluate_quorum_law(body))
            if p=='/evaluate/policy':
                policy=body.get('policy'); req=body.get('request')
                if not isinstance(policy,dict) or not isinstance(req,dict): return self._json(400,{'error':'policy and request objects required'})
                return self._json(200, evaluate(policy,req))
            if p=='/export/siem':
                # wrap a decision/result as a SIEM event
                ev={'event_type':'quorum.decision','ts':__import__('time').time(),'decision':body.get('decision'), 'result':body}
                return self._json(200, ev)
            return self._json(404,{'error':'not found'})
        def log_message(self, fmt, *args): pass
    HTTPServer((host,port),H).serve_forever()
