#!/usr/bin/env python3
"""serve.py [PORT]: the site (port/web/site) on http://127.0.0.1:PORT/ (default 8642), for this machine only."""
import http.server, os, sys, functools
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8642
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json"}
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()
    def log_message(self, *a): pass
print(f"Exile (Electron) at http://127.0.0.1:{PORT}/  (Ctrl+C to stop)", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=SITE)).serve_forever()
