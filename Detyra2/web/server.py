"""
Serveri web i Detyrës 2 (vetëm libraria standarde e Python-it, pa Flask).

    python web/server.py            # pastaj hapni http://localhost:8000
    python web/server.py --port 8080

* GET  /                 -> faqja (web/static/index.html)
* GET  /static/...       -> CSS / JS
* GET  /api/results      -> rezultatet e eksperimenteve (web/results.json, nga collect_results.py)
* POST /api/<detyra>/... -> ekzekuton logjikën në Python (shih api.py) dhe kthen JSON
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import api  # noqa: E402

STATIC = os.path.join(HERE, "static")
RESULTS = os.path.join(HERE, "results.json")


class Handler(BaseHTTPRequestHandler):
    server_version = "Detyra2/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[web] " + fmt % args + "\n")

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            path = "/static/index.html"
        if path == "/api/results":
            if os.path.exists(RESULTS):
                with open(RESULTS, "rb") as fh:
                    return self._send(200, fh.read())
            return self._send(404, {"error": "results.json mungon: ekzekutoni python web/collect_results.py"})
        if path.startswith("/download/torso/"):
            g = path.rsplit("/", 1)[-1]
            if g in ("easy", "medium", "hard"):
                f = os.path.join(api.ROOT, "4_torso_decompositions", "results", f"submission_{g}.json")
                if os.path.exists(f):
                    with open(f, "rb") as fh:
                        self.send_response(200)
                        data = fh.read()
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Disposition", f'attachment; filename="submission_{g}.json"')
                        self.send_header("Content-Length", str(len(data)))
                        self.end_headers()
                        self.wfile.write(data)
                        return
        if path == "/api/health":
            return self._send(200, {"ok": True})
        if path.startswith("/static/"):
            full = os.path.normpath(os.path.join(STATIC, path[len("/static/"):]))
            if full.startswith(STATIC) and os.path.isfile(full):
                ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
                if ctype.startswith("text/") or ctype.endswith("javascript"):
                    ctype += "; charset=utf-8"
                with open(full, "rb") as fh:
                    return self._send(200, fh.read(), ctype)
        self._send(404, {"error": "nuk u gjet"})

    def do_POST(self):
        path = self.path.split("?")[0]
        route = path[len("/api/"):] if path.startswith("/api/") else ""
        fn = api.ROUTES.get(route)
        if fn is None:
            return self._send(404, {"error": f"rruga /api/{route} nuk ekziston"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
            return self._send(200, fn(payload))
        except api.ApiError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # gabim i papritur: kthe mesazhin, mos e rrëzo serverin
            traceback.print_exc()
            return self._send(500, {"error": f"{type(e).__name__}: {e}"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port), Handler)
    url = f"http://localhost:{a.port}/"
    print(f"Detyra 2 – serveri po punon në {url}  (Ctrl+C për ta ndalur)")
    if not a.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nU ndal.")


if __name__ == "__main__":
    main()
