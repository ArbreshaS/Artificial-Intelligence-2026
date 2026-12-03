"""
Serveri web i Detyrës 2. E gjithë logjika është në Python; faqja vetëm i shfaq rezultatet.

    python web/server.py      ->  hapni http://localhost:8000
"""
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in ("1_blocked_nqueens", "2_sat_seating", "3_killer_sudoku", "4_torso_decompositions"):
    sys.path.insert(0, os.path.join(ROOT, folder))

import blocked_nqueens   # noqa: E402
import killer_sudoku     # noqa: E402
import seating_sat       # noqa: E402
import torso             # noqa: E402


def nqueens(req):
    if req.get("compare"):
        return {"rows": blocked_nqueens.compare()}
    instance = os.path.basename(req.get("instance", "example4.lp"))
    path = os.path.join(ROOT, "1_blocked_nqueens", "instances", instance)
    return blocked_nqueens.solve(path, req.get("heuristic", "adm"))


def sat(req):
    return seating_sat.solve()


def sudoku(req):
    name = os.path.basename(req.get("puzzle", "puzzle1.json"))
    return killer_sudoku.solve_file(os.path.join(ROOT, "3_killer_sudoku", "puzzles", name))


def torso_run(req):
    graph = req.get("graph", "easy")
    if graph not in torso.PROBLEM_ID:
        raise ValueError("graf i panjohur")
    constructions = max(1, min(int(req.get("constructions", 10)), 50))
    iterations = max(0, min(int(req.get("iterations", 1000)), 10000))
    algorithm = req.get("algorithm", "sa")
    if algorithm == "compare":
        return torso.compare(graph, constructions, iterations)
    if algorithm not in torso.ALGORITHMS:
        raise ValueError("algoritëm i panjohur")
    return torso.run(graph, algorithm, constructions, iterations)


ROUTES = {"/api/nqueens": nqueens, "/api/sat": sat, "/api/sudoku": sudoku, "/api/torso": torso_run}


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, content_type="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "web", "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html")
        self.send(404, {"error": "nuk u gjet"})

    def do_POST(self):
        handler = ROUTES.get(self.path)
        if not handler:
            return self.send(404, {"error": "nuk u gjet"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            request = json.loads(self.rfile.read(length) or b"{}")
            self.send(200, handler(request))
        except Exception as error:
            self.send(400, {"error": str(error)})


if __name__ == "__main__":
    print("Serveri po punon në http://localhost:8000  (Ctrl+C për ta ndalur)")
    webbrowser.open("http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
