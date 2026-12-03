"""
Torso Decompositions (ESA SpOC 3) me metaheuristika: GRASP + Simulated Annealing

Zgjidhja x = [p_1, ..., p_n, t]: një permutacion i nyjeve dhe një prag t.
Nyjet eliminohen sipas permutacionit; fqinjët "pasardhës" të secilës nyje bashkohen në klikë.
Torso = n - t nyjet e fundit, gjerësia = outdegree maksimal brenda torsos.
Objektivat: torso sa më e madhe (t i vogël) dhe gjerësi sa më e vogël.

Përdorimi:
    python torso.py easy 20 3000    # grafi, ndërtime GRASP, iteracione SA
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_WIDTH = 501                         # sipas rregullave, gjerësitë > 500 vlerësohen si 501
PROBLEM_ID = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}


def load_graph(name):
    edges = [tuple(map(int, line.split()[:2])) for line in open(os.path.join(HERE, "data", f"{name}.gr"))
             if line.strip()]
    n = max(max(e) for e in edges) + 1
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return adj


def out_degrees(perm, adj):
    """Outdegree i çdo pozicioni pas eliminimit (përfshirë brinjët e shtuara).

    Në vend që të shtohen të gjitha brinjët e klikës, fqinjët pasardhës të u-së i kalohen
    vetëm pasardhësit të parë v; kur të eliminohet v, klika krijohet në mënyrë transitive.
    Bashkësitë ruhen si bitset (numra të plotë), ku biti i = pozicioni i në permutacion."""
    pos = {v: i for i, v in enumerate(perm)}
    later = [sum(1 << pos[w] for w in adj[v] if pos[w] > i) for i, v in enumerate(perm)]
    degree = []
    for i in range(len(perm)):
        s = later[i]
        degree.append(bin(s).count("1"))
        if s:
            first = (s & -s).bit_length() - 1                  # pasardhësi i parë
            later[first] |= s & ~(1 << first)
    return degree


def width_per_threshold(degree):
    """W[t] = gjerësia e torsos kur ajo fillon në pozicionin t = max(degree[t:])."""
    widths, current = [0] * len(degree), 0
    for i in range(len(degree) - 1, -1, -1):
        current = max(current, degree[i])
        widths[i] = current
    return widths


def score(perm, adj):
    """Sa më i madh aq më mirë: sipërfaqja e kurbës (t, W[t]) = hypervolume i saj.
    Termi i vogël dytësor preferon permutacionet me më pak nyje me outdegree të lartë."""
    degree = out_degrees(perm, adj)
    widths = width_per_threshold(degree)
    area = sum(MAX_WIDTH - min(w, MAX_WIDTH) for w in widths)
    return area - sum(d ** 3 for d in degree) / (len(degree) * MAX_WIDTH ** 3 + 1), widths, degree


def min_degree_order(adj, rng=None, alpha=0):
    """Ndërtim greedy: elimino gjithmonë një nyje me shkallë minimale.
    Me alpha > 0 (GRASP) zgjidhet rastësisht një nyje me shkallë <= minimumi + alpha."""
    graph = [set(a) for a in adj]
    remaining = set(range(len(adj)))
    order = []
    while remaining:
        low = min(len(graph[u]) for u in remaining)
        if alpha:
            v = rng.choice([u for u in remaining if len(graph[u]) <= low + alpha])
        else:
            v = next(u for u in remaining if len(graph[u]) == low)
        order.append(v)
        remaining.remove(v)
        neighbours = graph[v]
        for a in neighbours:
            graph[a] |= neighbours - {a}                       # fqinjët bëhen klikë
            graph[a].discard(v)
    return order


def neighbour(perm, degree, rng):
    """Lëvizje e rastit në permutacion (një nga tre llojet):
    - zhvendos një nyje disa pozicione më larg (insert lokal),
    - shkëmbe dy nyje të afërta (swap),
    - zhvendos një nyje me outdegree të lartë ("fytin e ngushtë") në një pozicion të rastit."""
    new = perm[:]
    n = len(new)
    move = rng.random()
    if move < 0.4:
        i = rng.randrange(n)
        new.insert(min(n - 1, max(0, i + rng.randint(-50, 50))), new.pop(i))
    elif move < 0.7:
        i = rng.randrange(n)
        j = min(n - 1, max(0, i + rng.randint(-20, 20)))
        new[i], new[j] = new[j], new[i]
    else:
        i = max(rng.sample(range(n), 16), key=lambda k: degree[k])
        new.insert(rng.randrange(n), new.pop(i))
    return new


def update_front(front, perm, widths):
    """Ruaj për çdo gjerësi t-në më të vogël (pikat jo-të-dominuara) bashkë me permutacionin."""
    for t, w in enumerate(widths):
        if w <= 500 and (t == 0 or widths[t - 1] != w) and (w not in front or t < front[w][0]):
            front[w] = (t, perm)


def pareto(front):
    """Heq pikat e dominuara: kthen [(t, w, perm)] me t rritës dhe w zbritës."""
    points, best_t = [], math.inf
    for w in sorted(front):
        t, perm = front[w]
        if t < best_t:
            points.append((t, w, perm))
            best_t = t
    return sorted(points)


def hypervolume(points, n):
    """Hypervolume me pikë referimi (n, 501) për objektivat min t dhe min w."""
    points = sorted((t, w) for t, w, *_ in points)
    return sum((next_t - t) * (MAX_WIDTH - w)
               for (t, w), next_t in zip(points, [p[0] for p in points[1:]] + [n]))


def choose_20(points, n):
    """Lejohen 20 vektorë: hiq një nga një pikën që humb më pak hypervolume."""
    points = list(points)
    while len(points) > 20:
        loss = [hypervolume(points, n) - hypervolume(points[:k] + points[k + 1:], n) for k in range(len(points))]
        points.pop(loss.index(min(loss)))
    return points


def grasp_sa(adj, constructions, iterations, seed=0, temperature=20.0, cooling_end=0.5):
    """1) GRASP: disa ndërtime të randomizuara Min-Degree, ruhet më e mira.
       2) Simulated Annealing (local search) duke filluar nga ajo zgjidhje."""
    rng = random.Random(seed)
    front = {}
    best = min_degree_order(adj)                               # Min-Degree i zakonshëm (baza)
    best_score, widths, _ = score(best, adj)
    update_front(front, best, widths)
    start_hv = hypervolume(pareto(front), len(adj))
    for _ in range(constructions):                             # faza 1: GRASP
        perm = min_degree_order(adj, rng, alpha=3)
        perm_score, widths, _ = score(perm, adj)
        update_front(front, perm, widths)
        if perm_score > best_score:
            best, best_score = perm, perm_score

    current, (current_score, widths, degree) = best, score(best, adj)     # faza 2: SA
    cooling = (cooling_end / temperature) ** (1 / max(1, iterations))
    for _ in range(iterations):
        candidate = neighbour(current, degree, rng)
        candidate_score, widths, candidate_degree = score(candidate, adj)
        update_front(front, candidate, widths)
        delta = candidate_score - current_score
        if delta >= 0 or rng.random() < math.exp(delta / temperature):   # kriteri i pranimit
            current, current_score, degree = candidate, candidate_score, candidate_degree
        temperature *= cooling
    return pareto(front), start_hv


def run(graph="easy", constructions=20, iterations=2000, seed=0, save=False):
    adj = load_graph(graph)
    n = len(adj)
    start = time.perf_counter()
    front, start_hv = grasp_sa(adj, constructions, iterations, seed)
    chosen = choose_20(front, n)
    for t, w, perm in chosen:                                  # kontroll i pavarur
        assert width_per_threshold(out_degrees(perm, adj))[t] == w
    submission = [{"decisionVector": [list(perm) + [t] for t, w, perm in chosen],
                   "problem": PROBLEM_ID[graph], "challenge": "spoc-3-torso-decompositions"}]
    if save:
        os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
        json.dump(submission, open(os.path.join(HERE, "results", f"submission_{graph}.json"), "w"))
    return {"graph": graph, "n": n, "constructions": constructions, "iterations": iterations, "seconds": round(time.perf_counter() - start, 1),
            "start_hv": start_hv / (n * MAX_WIDTH), "hv": hypervolume(chosen, n) / (n * MAX_WIDTH),
            "points": [{"size": n - t, "width": w} for t, w, _ in chosen], "submission": submission}


if __name__ == "__main__":
    graph = sys.argv[1] if len(sys.argv) > 1 else "easy"
    constructions = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    iterations = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
    result = run(graph, constructions, iterations, save=True)
    print(f"Grafi {graph} (n={result['n']}): {constructions} ndërtime GRASP + {iterations} iteracione SA, "
          f"{result['seconds']} s")
    print(f"Hypervolume (i normalizuar): Min-Degree {result['start_hv']:.4f} -> GRASP + SA {result['hv']:.4f}")
    print("Fronti (madhësia e torsos, gjerësia): " +
          ", ".join(f"({p['size']}, {p['width']})" for p in result["points"]))
    print(f"Dorëzimi u ruajt në results/submission_{graph}.json")
