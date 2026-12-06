import unittest, threading, json, io
from contextlib import redirect_stdout, redirect_stderr
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from main import Bridge, discover, main
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,data):
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(data).encode())
    def do_GET(self): self.send({'data':[{'id':'test-model'}]})
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.payload=data
        self.send({'choices':[{'message':{'content':'SOLUMA'}}]})
class Tests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler); self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start(); self.url=f'http://127.0.0.1:{self.server.server_port}/v1'
    def tearDown(self): self.server.shutdown(); self.server.server_close(); self.thread.join()
    def test_chat(self):
        b,m=discover(self.url,5); self.assertEqual(b.chat(m,'question','reference'),'SOLUMA'); self.assertEqual(self.server.payload['messages'][-1]['content'],'question'); self.assertIn('reference',self.server.payload['messages'][1]['content'])
    def test_selftest(self):
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()): self.assertEqual(main(['--base-url',self.url,'--self-test']),0)
    def test_unknown_model(self):
        with self.assertRaises(RuntimeError): discover(self.url,5,'missing')
    def test_remote_rejected(self):
        for url in ['http://example.com/v1','http://localhost/v1','http://127.0.0.1/v1?x=1']:
            with self.assertRaises(ValueError): Bridge(url)
    def test_failure_exit(self):
        with redirect_stderr(io.StringIO()): self.assertEqual(main(['--base-url','http://example.com/v1','--task','test']),1)
if __name__=='__main__': unittest.main()
