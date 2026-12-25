# static server with fault modes: ok | cut (connection dropped) | hang (accepts, never answers) | filter (200 block page) | slow
import http.server,os,sys,time,urllib.parse,json,threading
S={'mode':'ok','root':sys.argv[2],'fail':[], 'kbps':0,'log':[]}
class H(http.server.SimpleHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a):pass
    def translate_path(self,p):
        p=urllib.parse.unquote(p.split('?')[0]).lstrip('/')
        if p.startswith('pishi/'):p=p[6:]
        return os.path.join(S['root'],p)
    def do_GET(self):
        if self.path.startswith('/__set?'):
            q=urllib.parse.parse_qs(self.path.split('?',1)[1])
            for k,v in q.items(): S[k]=v[0].split(',') if k=='fail' else (int(v[0]) if k=='kbps' else v[0])
            if 'reset' in q:S['log']=[]
            b=json.dumps({'log':S['log']}).encode();self.send_response(200);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
        S['log'].append(self.path); m=S['mode']
        hit=any(f and f in self.path for f in S['fail'])
        if m=='cut' or (m=='some' and hit): self.connection.close();self.close_connection=True;return
        if m=='hang': time.sleep(120);return
        if m=='filter':
            b=b'<html><body><iframe src="http://10.10.34.34"></iframe>BLOCKED</body></html>'
            self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
        f=self.translate_path(self.path)
        if os.path.isdir(f): f=os.path.join(f,'index.html')
        if not os.path.exists(f): self.send_error(404);return
        d=open(f,'rb').read();self.send_response(200);self.send_header('Content-Type',self.guess_type(f));self.send_header('Content-Length',str(len(d)));self.send_header('Cache-Control','no-store' if S.get('nostore') else 'max-age=0');self.end_headers()
        if S['kbps']:
            c=S['kbps']*1024//8//10
            for i in range(0,len(d),c): self.wfile.write(d[i:i+c]);time.sleep(.1)
        else:self.wfile.write(d)
class T(http.server.ThreadingHTTPServer): daemon_threads=True
T(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
