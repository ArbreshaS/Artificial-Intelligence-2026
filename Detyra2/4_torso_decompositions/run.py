"""
Ekzekuton eksperimentin për një graf: zgjidhjet greedy + Hill Climbing, Simulated Annealing
dhe Iterated Local Search me buxhet të barabartë vlerësimesh; ruan frontin, grafikët dhe
skedarin e dorëzimit (JSON) për platformën e ESA-s.

    python run.py easy   --budget 20000
    python run.py medium --budget 6000
    python run.py hard   --budget 600
"""
import argparse
import json
import os
import random
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from torso import (Archive, bfs_order, evaluate, grasp, hill_climbing, iterated_local_search, load_graph,
                   make_submission, min_degree_order, save_json, simulated_annealing, torso_fitness)

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROBLEM_ID = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph", choices=list(PROBLEM_ID))
    ap.add_argument("--budget", type=int, default=5000, help="vlerësime për algoritëm")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no-minfill", action="store_true")
    ap.add_argument("--grasp-iters", type=int, default=60)
    ap.add_argument("--alpha", type=float, default=3.0)
    a = ap.parse_args()

    os.makedirs("results", exist_ok=True)
    n, adj = load_graph(f"data/{a.graph}.gr")
    m = sum(len(s) for s in adj) // 2
    print(f"Grafi {a.graph}: n={n}, m={m}")
    rng = random.Random(a.seed)
    report = {"graph": a.graph, "n": n, "m": m, "budget": a.budget, "max_hv": n * 501, "initial": {}, "algorithms": {}}

    # --- 1. zgjidhjet fillestare greedy
    combined = Archive(n)
    inits = {}
    t0 = time.perf_counter()
    for k in range(5):
        inits[f"min-degree#{k}"] = min_degree_order(adj, random.Random(a.seed + k))
    if not a.no_minfill:
        inits["min-fill"] = min_degree_order(adj, fill=True)
    inits["bfs"] = bfs_order(adj)
    rp = list(range(n)); rng.shuffle(rp)
    inits["random"] = rp
    for name, p in inits.items():
        val, W = evaluate(p, adj)
        ar = Archive(n); ar.add(p, W); combined.add(p, W)
        report["initial"][name] = {"area": val, "width_full": W[0], "hv": ar.hv()}
        print(f"  {name:14s} area={val:10.2f}  gjerësia(t=0)={W[0]:4d}")
    print(f"  (koha e greedy: {time.perf_counter() - t0:.1f}s)")
    start_name = max(inits, key=lambda k: report["initial"][k]["area"])
    start = inits[start_name]
    report["start"] = start_name
    print(f"Pika fillestare për local search: {start_name}\n")

    # --- 2. metaheuristikat me të njëjtin buxhet
    algos = {
        "Hill Climbing": lambda ar, lg: hill_climbing(start, adj, ar, a.budget, random.Random(a.seed), log=lg),
        "Simulated Annealing": lambda ar, lg: simulated_annealing(start, adj, ar, a.budget, random.Random(a.seed), log=lg),
        "Iterated Local Search": lambda ar, lg: iterated_local_search(start, adj, ar, a.budget, random.Random(a.seed),
                                                                       inner=max(50, a.budget // 40), log=lg),
    }
    grasp_state = {}

    def run_grasp(ar, lg):
        best, val = grasp(adj, ar, a.grasp_iters, random.Random(a.seed), alpha=a.alpha, log=lg)
        grasp_state["best"], grasp_state["archive"] = best, ar
        return best, val

    def run_grasp_sa(ar, lg):
        for w, (t_, p) in grasp_state["archive"].best.items():
            ar.best.setdefault(w, (t_, p))
        ar._prune()
        return simulated_annealing(grasp_state["best"], adj, ar, a.budget, random.Random(a.seed), log=lg)

    algos["GRASP (Min-Degree i randomizuar)"] = run_grasp
    algos["GRASP + Simulated Annealing"] = run_grasp_sa
    logs = {}
    archives = {}
    for name, fn in algos.items():
        ar = Archive(n)
        for p in inits.values():      # të gjithë fillojnë me të njëjtat zgjidhje greedy në arkiv
            ar.add(p, evaluate(p, adj)[1])
        lg = []
        t = time.perf_counter()
        best, val = fn(ar, lg)
        dt = time.perf_counter() - t
        sel = ar.select(20)
        from torso import hypervolume
        hv20 = hypervolume([(t_, w_) for t_, w_, _ in sel], n)
        report["algorithms"][name] = {"best_area": val, "archive_hv": ar.hv(), "hv_20": hv20,
                                      "hv_20_norm": hv20 / (n * 501), "time_s": dt,
                                      "front": [{"t": t_, "size": n - t_, "width": w_} for t_, w_ in ar.points()],
                                      "log": [{"evals": e, "value": v, "hv_norm": h / (n * 501)} for e, v, h in lg]}
        logs[name] = lg
        archives[name] = ar
        for w, (t_, p) in ar.best.items():
            cur = combined.best.get(w)
            if cur is None or t_ < cur[0]:
                combined.best[w] = (t_, p)
        combined._prune()
        print(f"{name:34s} vlera më e mirë={val:10.2f}  HV(20 pika)={hv20:9d} ({hv20 / (n * 501):.4f})  kohë={dt:6.1f}s")

    # --- 3. dorëzimi nga arkivi i kombinuar
    chosen = combined.select(20)
    from torso import hypervolume
    hv_final = hypervolume([(t, w) for t, w, _ in chosen], n)
    for t, w, p in chosen:                     # verifikim i pavarur i çdo vektori
        size, width = torso_fitness(list(p) + [t], adj)
        assert size == n - t and width == w
    sub = make_submission(chosen, PROBLEM_ID[a.graph])
    save_json(sub, f"results/submission_{a.graph}.json")
    report["final"] = {"hv": hv_final, "hv_norm": hv_final / (n * 501),
                       "points": [{"t": t, "size": n - t, "width": w} for t, w, _ in chosen]}
    with open(f"results/report_{a.graph}.json", "w") as fh:
        json.dump(report, fh, indent=1)
    print(f"\nFronti final (≤20 vektorë): HV={hv_final} ({hv_final / (n * 501):.4f} e maksimumit {n}·501)")
    print("  " + ", ".join(f"(madhësia={n - t}, gjerësia={w})" for t, w, _ in chosen))

    # --- 4. grafikët
    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    for name, ar in archives.items():
        pts = ar.points()
        ax[0].step([n - t for t, _ in pts], [w for _, w in pts], where="post", label=name)
    ax[0].scatter([n - t for t, _, _ in chosen], [w for _, w, _ in chosen], c="k", s=14, zorder=5, label="20 të zgjedhurat")
    ax[0].set_xlabel("madhësia e torsos (n - t)  ↑"); ax[0].set_ylabel("gjerësia  ↓")
    ax[0].set_title(f"Fronti Pareto – {a.graph} (n={n})"); ax[0].legend(); ax[0].grid(alpha=.3)
    for name, lg in logs.items():
        if lg and not name.startswith("GRASP ("):
            ax[1].plot([x for x, _, _ in lg], [h / (n * 501) for _, _, h in lg], label=name)
    ax[1].set_xlabel("vlerësime"); ax[1].set_ylabel("HV e arkivit (e normalizuar)")
    ax[1].set_title("Konvergjenca"); ax[1].legend(); ax[1].grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(f"results/plot_{a.graph}.png", dpi=110)


if __name__ == "__main__":
    main()
