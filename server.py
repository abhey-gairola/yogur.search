from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json, os, time, threading
from engine import search

STATIC = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8')}
# Basic temporary, per-IP rate limiting. An edge proxy is required before substantial public traffic.
requests = {}
lock = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    server_version = 'Yogur'
    sys_version = ''
    def log_message(self, fmt, *args):
        pass  # Avoid application access logging; upstream infrastructure may log.
    def reply(self, code, body, kind='text/plain; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Permissions-Policy', 'geolocation=(), microphone=(), camera=()')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/health':
            return self.reply(200, b'OK')
        if path not in STATIC:
            return self.reply(404, b'Not found')
        f, kind = STATIC[path]
        self.reply(200, Path(__file__).with_name(f).read_bytes(), kind)
    def do_POST(self):
        if self.path != '/api/v1/search':
            return self.reply(404, b'Not found')
        if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
            return self.reply(415, b'JSON required')
        # Since only direct remote IP is used, all clients behind a proxy may share a bucket.
        ip = self.client_address[0]
        now = time.monotonic()
        with lock:
            entries = [t for t in requests.get(ip, []) if now-t < 60]
            if len(entries) >= 60:
                requests[ip] = entries
                return self.reply(429, b'Too many requests')
            entries.append(now)
            requests[ip] = entries
            if len(requests) > 2048:
                requests.clear()
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 4096:
                raise ValueError()
            q = json.loads(self.rfile.read(n))['query']
            if not isinstance(q, str) or len(q) > 300:
                raise ValueError()
            data = json.dumps({'results': search(q)}, ensure_ascii=False).encode('utf-8')
        except (ValueError, KeyError, TypeError, UnicodeError):
            return self.reply(400, b'Invalid request')
        self.reply(200, data, 'application/json; charset=utf-8')

if __name__ == '__main__':
    from engine import connect
    from crawler import crawl

    def bootstrap():
        try:
            with connect() as db:
                count = db.execute(
                    'SELECT count(*) FROM pages'
                ).fetchone()[0]

            if count == 0:
                count = crawl([
                    'https://example.org/',
                    'https://docs.python.org/3/tutorial/index.html'
                ], 12)
                print(f'Indexed {count} pages', flush=True)

        except Exception as exc:
            print('Crawler error:', type(exc).__name__, flush=True)

    threading.Thread(target=bootstrap, daemon=True).start()
    port = int(os.environ.get('PORT', '8000'))
    print(f'Yogur listening on {port}', flush=True)
    ThreadingHTTPServer(('0.0.0.0', port), Handler).serve_forever()
