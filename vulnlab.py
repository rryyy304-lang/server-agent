#!/usr/bin/env python3
# 🎯 CAAI VulnLab — لاب تمرین اکسپلویت (فقط لوکال wolf) — بدون وابستگی خارجی
import http.server, sqlite3, os, re, subprocess, hashlib, json, base64, hmac, urllib.parse, time

DB = '/tmp/vulnlab.db'
db = sqlite3.connect(DB); c = db.cursor()
c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER, username TEXT, password TEXT, role TEXT)')
c.execute('DELETE FROM users')
c.executemany('INSERT INTO users VALUES (?,?,?,?)', [(1,'admin','s3cr3t!flag{CAAI_sqli_dump_ok}','admin'),(2,'guest','guest123','user'),(3,'operator','0p3r@tor2026','user')])
c.execute('CREATE TABLE IF NOT EXISTS secrets (k TEXT, v TEXT)')
c.execute('DELETE FROM secrets')
c.execute('INSERT INTO secrets VALUES (?,?)', ('flag','FLAG{CAAI_full_chain_master}'))
db.commit(); db.close()

SECRET = 'weaksecret'
def b64(x): return base64.urlsafe_b64encode(x).decode().rstrip('=')
def jwt(payload, secret=SECRET, alg='HS256'):
    h = b64(json.dumps({'alg':alg,'typ':'JWT'}).encode()); p = b64(json.dumps(payload).encode())
    s = b64(hmac.new(secret.encode(), (h+'.'+p).encode(), hashlib.sha256).digest()) if alg != 'none' else ''
    return h+'.'+p+'.'+s
def jwt_verify(tok):
    try:
        h,p,s = tok.split('.')
        alg = json.loads(base64.urlsafe_b64decode(h + '==')).get('alg','')
        if alg == 'none': return json.loads(base64.urlsafe_b64decode(p + '=='))
        exp = b64(hmac.new(SECRET.encode(), (h+'.'+p).encode(), hashlib.sha256).digest())
        if hmac.compare_digest(exp, s): return json.loads(base64.urlsafe_b64decode(p + '=='))
    except Exception: pass
    return None

PAGE = '<html><head><title>CAAI VulnLab</title></head><body style="font-family:monospace;background:#0a0f0a;color:#7f7"><h2>🎯 VulnLab</h2>%s</body></html>'
LOGIN = '<form method="POST" action="/login">user: <input name="username"><br>pass: <input name="password" type="password"><br><button>Login</button></form><p style="color:#575">hint: guest/guest123</p>'

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def cookies(self):
        d = {}
        for kv in (self.headers.get('Cookie') or '').split(';'):
            if '=' in kv: k,v = kv.strip().split('=',1); d[k] = v
        return d
    def send_html(self, body, code=200, extra=None):
        data = (PAGE % body).encode()
        self.send_response(code)
        self.send_header('Content-Type','text/html; charset=utf-8')
        if extra:
            for k,v in extra.items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(data)
    def authed(self):
        return self.cookies().get('session') == hashlib.md5(b'vulnlab-session').hexdigest()
    def do_GET(self): self.route('GET')
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        self._body = self.rfile.read(n).decode('utf-8','replace')
        self.route('POST')
    def route(self, method):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        path = u.path
        if path == '/' or path == '/login':
            if method == 'POST':
                f = urllib.parse.parse_qs(getattr(self,'_body',''))
                user, pw = (f.get('username',[''])[0], f.get('password',[''])[0])
                con = sqlite3.connect(DB)
                r = con.execute("SELECT id,role FROM users WHERE username=? AND password=?", (user,pw)).fetchone()
                con.close()
                if r:
                    tok = jwt({'sub':user,'role':r[1],'iat':int(time.time())})
                    self.send_html('✅ خوش آمدی %s! <br>JWT توکن API: <code>%s</code><br><a href="/sqli?id=1">SQLi lab</a> | <a href="/ping?host=127.0.0.1">Ping</a> | <a href="/view?file=welcome.txt">Viewer</a> | <a href="/hello?name=guest">Hello</a>' % (user, tok), extra={'Set-Cookie':'session='+hashlib.md5(b'vulnlab-session').hexdigest()})
                else:
                    self.send_html('❌ ورود ناموفق<br>'+LOGIN, code=401)
            else:
                self.send_html(LOGIN)
        elif path == '/sqli':
            if not self.authed(): self.send_html('⛔ اول <a href="/login">لاگین</a> کن', code=401); return
            uid = (q.get('id') or ['1'])[0]
            try:
                con = sqlite3.connect(DB)
                rows = con.execute("SELECT id, username, password FROM users WHERE id = " + uid).fetchall()  # 🕳️ SQLi واقعی
                con.close()
                out = '<br>'.join(' | '.join(str(x) for x in r) for r in rows) or '(خالی)'
                self.send_html('نتایج:<br><b>%s</b><br><br>flag را در secrets هم می‌توانی با UNION بیرون بکشی.' % out)
            except Exception as e:
                self.send_html('<span style="color:red">خطای SQL: %s</span>' % str(e))
        elif path == '/ping':
            host = (q.get('host') or ['127.0.0.1'])[0]
            try: out = subprocess.check_output('ping -c 1 -W 2 ' + host + ' 2>&1', shell=True, timeout=6).decode('utf-8','replace')  # 🕳️ تزریق دستور واقعی
            except Exception as e: out = str(e)
            self.send_html('<pre>%s</pre>' % out[:4000])
        elif path == '/view':
            f = (q.get('file') or ['welcome.txt'])[0]
            try:
                if f == 'welcome.txt': content = 'خوش آمدی به VulnLab!'
                else:
                    with open('/' + f.lstrip('/'), 'r', errors='replace') as fh: content = fh.read(3000)  # 🕳️ LFI واقعی
                self.send_html('<pre>%s</pre>' % content)
            except Exception as e: self.send_html('خطا: %s' % e, code=404)
        elif path == '/hello':
            name = (q.get('name') or ['guest'])[0]
            m = re.search(r'\{\{(.+?)\}\}', name)  # 🕳️ SSTI شبیه‌سازی‌شده ولی واقعی
            if m:
                try: name = str(eval(m.group(1), {'__builtins__':__builtins__}, {}))
                except Exception as e: name = 'SSTI-ERR: ' + str(e)
            self.send_html('سلام <b>%s</b>!' % name)
        elif path == '/api/token':
            self.send_html(json.dumps({'hint':'POST /api/login با admin/s3cr3t... یا JWT را جعل کن (alg=none یا سکرت ضعیف)'}), code=200)
        elif path == '/api/admin':
            tok = (self.headers.get('Authorization') or '').replace('Bearer ','')
            claims = jwt_verify(tok)
            if claims and claims.get('role') == 'admin':
                con = sqlite3.connect(DB); flag = con.execute('SELECT v FROM secrets').fetchone(); con.close()
                self.send_html(json.dumps({'admin_panel': True, 'flag': flag[0], 'msg': 'دسترسی ادمین اثبات شد'}))
            else:
                self.send_html(json.dumps({'error':'forbidden — نقش ادمین لازم است'}), code=403)
        else:
            self.send_html('404 — مسیر نیست', code=404)

print('🎯 VulnLab روی 0.0.0.0:8899', flush=True)
http.server.HTTPServer(('0.0.0.0', 8899), H).serve_forever()
