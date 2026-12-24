#!/usr/bin/env python3
"""serve.py — static file server with security headers for firstfriction.com.

Replaces bare `python3 -m http.server` so the origin sends HSTS, frame-blocking,
content-type sniffing protection, and a restrictive CSP. Serves the repo root.

Usage: python3 pipeline/serve.py [port]   (default 3080)
"""
import http.server, functools, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

SECURITY_HEADERS = {
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "form-action https://buttondown.com; "
        "frame-ancestors 'none'"
    ),
}

class SecureHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)
        # don't let the Cloudflare edge pin stale copies of this site's files
        if self.path.split('?')[0].endswith(('.html', '.css')):
            self.send_header('Cache-Control', 'no-cache, must-revalidate')
        super().end_headers()

def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 3080
    handler = functools.partial(SecureHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"serving {ROOT} on 127.0.0.1:{port} with security headers")
        httpd.serve_forever()

if __name__ == "__main__":
    main()
