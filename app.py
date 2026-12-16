from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, math, os
from intent_model import analyze
BASE=Path(__file__).parent
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/':
            data=(BASE/'index.html').read_bytes()
            self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
        elif self.path=='/health':
            self.send_json({'ok':True})
        else: self.send_error(404)
    def send_json(self,data,status=200):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_POST(self):
        if self.path!='/api/analyze': self.send_error(404); return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0 < length <= 20000: raise ValueError('Invalid input length')
            d=json.loads(self.rfile.read(length))
            intent,context=str(d.get('intent',''))[:2000],str(d.get('context',''))[:2000]
            operation=d.get('operation'); amount=float(d.get('amount'))
            if operation not in ('send','receive') or not math.isfinite(amount) or amount<=0:
                raise ValueError('Enter a positive amount and a valid direction.')
            self.send_json(analyze(intent,context,operation,amount,str(d.get('recipient',''))[:100],str(d.get('expected',''))[:100]))
        except (ValueError,TypeError,KeyError,AttributeError) as e: self.send_json({'error':str(e)},400)
    def log_message(self,*args): pass # Do not log financial user content.
if __name__=='__main__':
    port=int(os.environ.get('PORT','8000'))
    print(f'PayRakshak AI prototype: http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
