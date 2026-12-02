"""
Ekzekuton eksperimentet e të katër detyrave (logjika në Python) dhe i ruan rezultatet në
web/results.json, të cilat faqja web i shfaq. Detyra 4 lexon raportet e krijuara nga
4_torso_decompositions/run.py (ato zgjasin disa minuta, prandaj ekzekutohen veç).

    python web/collect_results.py            # ~3-4 minuta
    python web/collect_results.py --quick    # version i shkurtër për testim
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import api  # noqa: E402
from api import ROOT, ks, nq  # noqa: E402


def collect_nqueens(quick):
    print("[1] Blocked N-Queens ...")
    out = {}
    # shembulli nga faqja e garës ASP
    with open(os.path.join(ROOT, "1_blocked_nqueens", "instances", "example4.lp")) as fh:
        out["example"] = api.nqueens_solve({"instance": fh.read(), "heuristic": "adm", "start_seed": 0})
    with open(os.path.join(ROOT, "1_blocked_nqueens", "instances", "n8.lp")) as fh:
        out["example8"] = api.nqueens_solve({"instance": fh.read(), "heuristic": "adm", "start_seed": 0})
    # admissibility e saktë (h* me BFS mbi gjithë hapësirën)
    out["verify"] = [api.nqueens_verify({"n": 6, "seed": 1})]
    if not quick:
        out["verify"].append(api.nqueens_verify({"n": 7, "seed": 3}))
    # eksperimenti krahasues
    rows = []
    sizes = [6, 8] if quick else [6, 8, 10, 12]
    for n in sizes:
        for seed in (1, 2, 3):
            n_, blocked = nq.generate_instance(n, 0.15, seed)
            start = nq.initial_state(n, blocked, seed + 1000)
            for key, (name, h) in nq.HEURISTICS.items():
                res = nq.astar(n, blocked, start, h, max_expansions=50000, time_limit=60)
                if res["status"] == "ok":
                    nq.validate(res["goal"], n, blocked)
                rows.append({"n": n, "seed": seed, "key": key, "name": name, "status": res["status"],
                             "cost": res["cost"], "expanded": res["expanded"], "time": res["time"],
                             "h_start": h(start, n)})
            print(f"    N={n} seed={seed}")
    out["experiment"] = rows
    out["heuristics"] = {k: v[0] for k, v in nq.HEURISTICS.items()}
    return out


def collect_sat():
    print("[2] SAT ...")
    res = []
    for path in sorted(glob.glob(os.path.join(ROOT, "2_sat_seating", "instances", "*.json"))):
        with open(path) as fh:
            inst = json.load(fh)
        r = api.sat_solve({"instance": inst})
        r["name"] = os.path.basename(path)
        res.append(r)
        print(f"    {r['name']}: {r['status']}")
    return res


def collect_sudoku(quick):
    print("[3] Killer Sudoku ...")
    res = []
    for path in sorted(glob.glob(os.path.join(ROOT, "3_killer_sudoku", "puzzles", "*.json"))):
        p, data = ks.load(path)
        cages = [{"sum": s, "cells": [[x // 9 + 1, x % 9 + 1] for x in cells]} for s, cells in p.cages]
        sol = api.sudoku_solve({"cages": cages, "mode": "full"})
        cmp_rows = api.sudoku_compare({"cages": cages, "time_limit": 5 if quick else 30})["rows"]
        res.append({"name": os.path.basename(path), "cages": cages, "solution": sol, "compare": cmp_rows})
        print(f"    {os.path.basename(path)}")
    return res


def collect_torso():
    print("[4] Torso (nga raportet e run.py) ...")
    res = {}
    for g in ("easy", "medium", "hard"):
        path = os.path.join(ROOT, "4_torso_decompositions", "results", f"report_{g}.json")
        if os.path.exists(path):
            with open(path) as fh:
                res[g] = json.load(fh)
        else:
            print(f"    mungon {path} – ekzekutoni: python run.py {g}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    results = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "nqueens": collect_nqueens(a.quick),
        "sat": collect_sat(),
        "sudoku": collect_sudoku(a.quick),
        "torso": collect_torso(),
    }
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(results, fh)
    print(f"U ruajt web/results.json ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
