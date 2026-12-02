"""
Shtresa API: lidh faqen web me logjikën në Python të katër detyrave.
Çdo funksion merr një dict (JSON nga shfletuesi) dhe kthen një dict (JSON për shfletuesin).
E gjithë llogaritja bëhet këtu në Python; faqja HTML vetëm i shfaq rezultatet.
"""
from __future__ import annotations

import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("1_blocked_nqueens", "2_sat_seating", "3_killer_sudoku", "4_torso_decompositions"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import blocked_nqueens as nq          # noqa: E402
import seating_sat as sat             # noqa: E402
from cdcl import CDCLSolver           # noqa: E402
import killer_sudoku as ks            # noqa: E402
import torso                          # noqa: E402


class ApiError(Exception):
    pass


def _int(payload, key, default, lo, hi):
    try:
        v = int(payload.get(key, default))
    except (TypeError, ValueError):
        raise ApiError(f"'{key}' duhet të jetë numër i plotë")
    if not lo <= v <= hi:
        raise ApiError(f"'{key}' duhet të jetë në intervalin [{lo}, {hi}]")
    return v


# ---------------------------------------------------------------------------
# 1. Blocked N-Queens
# ---------------------------------------------------------------------------


def _nq_instance(p):
    if p.get("instance", "").strip():
        n, blocked = nq.parse_instance(p["instance"])
        if not 1 <= n <= 20:
            raise ApiError("N duhet të jetë 1..20 për A* në web")
    else:
        n = _int(p, "n", 8, 4, 16)
        density = float(p.get("density", 0.15))
        if not 0 <= density <= 0.6:
            raise ApiError("dendësia duhet të jetë 0..0.6")
        n, blocked = nq.generate_instance(n, density, _int(p, "seed", 1, 0, 10 ** 6))
    start = nq.initial_state(n, blocked, _int(p, "start_seed", 0, 0, 10 ** 6))
    return n, blocked, start


def _h_all(cols, n):
    return {k: h(cols, n) for k, (_, h) in nq.HEURISTICS.items()}


def nqueens_solve(p):
    try:
        n, blocked, start = _nq_instance(p)
    except ValueError as e:
        raise ApiError(str(e))
    key = p.get("heuristic", "adm")
    if key not in nq.HEURISTICS:
        raise ApiError("heuristikë e panjohur")
    weight = float(p.get("weight", 1.0))
    res = nq.astar(n, blocked, start, nq.HEURISTICS[key][1], weight=weight,
                   max_expansions=_int(p, "max_expansions", 100000, 100, 300000), time_limit=30)
    out = {
        "n": n, "blocked": sorted(blocked), "start": list(start), "heuristic": key,
        "heuristic_name": nq.HEURISTICS[key][0], "weight": weight,
        "h_start": _h_all(start, n), "status": res["status"], "expanded": res["expanded"],
        "generated": res["generated"], "time": res["time"], "instance_asp": nq.to_asp(n, blocked),
    }
    if res["status"] == "ok":
        nq.validate(res["goal"], n, blocked)
        out.update(goal=list(res["goal"]), cost=res["cost"], moves=[list(m) for m in res["path"]],
                   asp=nq.solution_to_asp(res["goal"]))
    return out


def nqueens_compare(p):
    try:
        n, blocked, start = _nq_instance(p)
    except ValueError as e:
        raise ApiError(str(e))
    rows = []
    for key, (name, h) in nq.HEURISTICS.items():
        res = nq.astar(n, blocked, start, h, max_expansions=_int(p, "max_expansions", 30000, 100, 200000),
                       time_limit=15)
        rows.append({"key": key, "name": name, "status": res["status"], "cost": res["cost"],
                     "expanded": res["expanded"], "time": res["time"], "h_start": h(start, n),
                     "admissible": key in ("adm", "excess3")})
    return {"n": n, "blocked": sorted(blocked), "start": list(start), "rows": rows}


def nqueens_verify(p):
    n = _int(p, "n", 6, 4, 7)
    n, blocked = nq.generate_instance(n, float(p.get("density", 0.15)), _int(p, "seed", 1, 0, 10 ** 6))
    dist = nq.exact_costs(n, blocked)
    rows = []
    for key, (name, h) in nq.HEURISTICS.items():
        viol = worst = cnt = 0
        ratio = 0.0
        for s, hs in dist.items():
            hv = h(s, n)
            if hv > hs:
                viol += 1
                worst = max(worst, hv - hs)
            if hs > 0:
                ratio += hv / hs
                cnt += 1
        rows.append({"key": key, "name": name, "violations": viol, "pct": 100 * viol / len(dist),
                     "max_over": worst, "mean_ratio": ratio / max(1, cnt)})
    return {"n": n, "blocked": sorted(blocked), "states": len(dist),
            "goals": sum(1 for v in dist.values() if v == 0), "rows": rows}


# ---------------------------------------------------------------------------
# 2. SAT
# ---------------------------------------------------------------------------


def sat_solve(p):
    if p.get("instance"):
        inst = p["instance"] if isinstance(p["instance"], dict) else json.loads(p["instance"])
    else:
        inst = sat.generate(_int(p, "seed", 1, 0, 10 ** 6), _int(p, "conflicts", 250, 0, 3000),
                            _int(p, "together", 25, 0, 200))
    for k in ("tables", "seats", "guests", "conflicts", "together"):
        if k not in inst:
            raise ApiError(f"instanca nuk ka fushën '{k}'")
    t0 = time.perf_counter()
    try:
        cnf, x = sat.encode(inst, symmetry_breaking=True)
    except KeyError as e:
        raise ApiError(f"mysafir i panjohur në lista: {e}")
    t1 = time.perf_counter()
    out = {"num_vars": cnf.num_vars, "main_vars": len(x) * len(x[0]), "num_clauses": len(cnf.clauses),
           "groups": cnf.groups, "encode_time": t1 - t0, "guests": len(inst["guests"]),
           "n_conflicts": len(inst["conflicts"]), "n_together": len(inst["together"]),
           "men": sum(g["gender"] == "M" for g in inst["guests"]),
           "women": sum(g["gender"] == "F" for g in inst["guests"])}
    if p.get("with_dimacs"):
        out["dimacs"] = cnf.to_dimacs(["seating SAT", "x(g,t) = g*T + t + 1"])
    limit = (inst["seats"] + inst.get("max_gender_diff", 3)) // 2
    for sex in ("M", "F"):
        cnt = sum(g["gender"] == sex for g in inst["guests"])
        if cnt > inst["tables"] * limit:
            out.update(status="UNSAT", reason=f"{cnt} persona të gjinisë {sex} > {inst['tables']}·{limit} vende",
                       solve_time=0.0, conflicts=0, decisions=0)
            return out
    solver = CDCLSolver(cnf.num_vars, cnf.clauses)
    res, model = solver.solve(time_limit=60)
    out.update(solve_time=time.perf_counter() - t1, conflicts=solver.conflicts, decisions=solver.decisions)
    if res is None:
        out["status"] = "TIMEOUT"
        return out
    if not res:
        out["status"] = "UNSAT"
        return out
    tables = sat.decode(model, x, inst)
    sat.verify(tables, inst)
    gender = {g["id"]: g["gender"] for g in inst["guests"]}
    out.update(status="SAT", verified=True,
               tables=[[{"id": g, "gender": gender[g]} for g in tab] for tab in tables],
               together=inst["together"][:200], conflicts_sample=inst["conflicts"][:30])
    return out


# ---------------------------------------------------------------------------
# 3. Killer Sudoku
# ---------------------------------------------------------------------------


def sudoku_solve(p):
    cages = p.get("cages")
    if not cages:
        raise ApiError("nuk ka kafaze")
    try:
        puzzle = ks.KillerSudoku(cages)
    except ValueError as e:
        raise ApiError(str(e))
    mode = p.get("mode", "full")
    if mode not in ("bt", "fc", "full"):
        raise ApiError("mënyrë e panjohur")
    sols, st, t = ks.solve(puzzle, mode, bool(p.get("lcv")), max_solutions=2, time_limit=30)
    if not sols:
        return {"status": "TIMEOUT" if t >= 30 else "NO_SOLUTION", "nodes": st.nodes,
                "backtracks": st.backtracks, "time": t}
    ks.check(puzzle, sols[0])
    return {"status": "OK", "grid": sols[0], "unique": len(sols) == 1, "nodes": st.nodes,
            "backtracks": st.backtracks, "time": t, "mode": mode, "lcv": bool(p.get("lcv"))}


def sudoku_generate(p):
    d = ks.generate(_int(p, "seed", 1, 0, 10 ** 6), bool(p.get("hard")))
    return {"cages": d["cages"], "source": d["source"]}


def sudoku_compare(p):
    puzzle = ks.KillerSudoku(p["cages"])
    rows = []
    for mode, lcv in (("bt", False), ("fc", False), ("full", False), ("full", True)):
        sols, st, t = ks.solve(puzzle, mode, lcv, max_solutions=1, time_limit=float(p.get("time_limit", 20)))
        rows.append({"mode": mode + ("+lcv" if lcv else ""), "nodes": st.nodes, "backtracks": st.backtracks,
                     "time": t, "status": "ok" if sols else "time-out"})
    return {"rows": rows}


# ---------------------------------------------------------------------------
# 4. Torso decompositions
# ---------------------------------------------------------------------------

_GRAPHS = {}


def _graph(name):
    if name not in _GRAPHS:
        _GRAPHS[name] = torso.load_graph(os.path.join(ROOT, "4_torso_decompositions", "data", f"{name}.gr"))
    return _GRAPHS[name]


TORSO_LIMITS = {"easy": 20000, "medium": 4000, "hard": 150}
PROBLEM_ID = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}


def torso_run(p):
    g = p.get("graph", "easy")
    if g not in TORSO_LIMITS:
        raise ApiError("graf i panjohur")
    algo = p.get("algorithm", "sa")
    budget = _int(p, "budget", 2000, 10, TORSO_LIMITS[g])
    seed = _int(p, "seed", 42, 0, 10 ** 6)
    n, adj = _graph(g)
    rng = random.Random(seed)
    archive = torso.Archive(n)
    t0 = time.perf_counter()
    start = torso.min_degree_order(adj, random.Random(seed))
    _, W = torso.evaluate(start, adj)
    archive.add(start, W)
    init_hv = archive.hv()
    log = []
    if algo == "hc":
        best, val = torso.hill_climbing(start, adj, archive, budget, rng, log=log)
    elif algo == "sa":
        best, val = torso.simulated_annealing(start, adj, archive, budget, rng, log=log)
    elif algo == "ils":
        best, val = torso.iterated_local_search(start, adj, archive, budget, rng, inner=max(50, budget // 40), log=log)
    elif algo in ("grasp", "grasp_sa"):
        iters = max(1, min(40 if g != "hard" else 4, budget // 100))
        best, val = torso.grasp(adj, archive, iters, rng, log=log, evals_per_iter=100)
        if algo == "grasp_sa":
            best, val = torso.simulated_annealing(best, adj, archive, budget, rng, log=log)
    else:
        raise ApiError("algoritëm i panjohur")
    chosen = archive.select(20)
    hv20 = torso.hypervolume([(t, w) for t, w, _ in chosen], n)
    for t, w, perm in chosen:
        assert torso.torso_fitness(list(perm) + [t], adj) == (n - t, w)
    return {
        "graph": g, "n": n, "algorithm": algo, "budget": budget, "time": time.perf_counter() - t0,
        "initial_hv_norm": init_hv / (n * 501), "hv20": hv20, "hv20_norm": hv20 / (n * 501),
        "front": [{"t": t, "size": n - t, "width": w} for t, w in archive.points()],
        "chosen": [{"t": t, "size": n - t, "width": w} for t, w, _ in chosen],
        "log": [{"evals": e, "value": v, "hv_norm": h / (n * 501)} for e, v, h in log],
        "submission": torso.make_submission(chosen, PROBLEM_ID[g]),
    }


ROUTES = {
    "nqueens/solve": nqueens_solve,
    "nqueens/compare": nqueens_compare,
    "nqueens/verify": nqueens_verify,
    "sat/solve": sat_solve,
    "sudoku/solve": sudoku_solve,
    "sudoku/generate": sudoku_generate,
    "sudoku/compare": sudoku_compare,
    "torso/run": torso_run,
}
