#!/usr/bin/env python3
"""serve.py [PORT]: the page (web/site) on http://127.0.0.1:PORT/ (default 8651), for this machine only.
A plain static server: .mjs and .js as JavaScript, .wasm as application/wasm, no caching."""
import http.server, os, sys, functools
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8651
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".js": "text/javascript",
                      ".wasm": "application/wasm", ".json": "application/json", ".ssd": "application/octet-stream", ".rom": "application/octet-stream"}
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()
    def log_message(self, *a): pass
print(f"Exile (Electron) at http://127.0.0.1:{PORT}/  (demo; ?play for the plain disc; Ctrl+C to stop)", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=SITE)).serve_forever()
