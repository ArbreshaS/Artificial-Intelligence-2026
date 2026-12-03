"""
Torso Decompositions (ESA SpOC 3) me metaheuristika:
GRASP (zgjidhja fillestare) + Hill Climbing / Simulated Annealing / Iterated Local Search,
dhe Neuroevolution (evoluohen peshat e një rrjeti neural që rendit nyjet).
Rezultati llogaritet si te ESA: -hypervolume me pikë referimi (n, n); më negativ = më mirë.

Zgjidhja x = [p_1, ..., p_n, t]: një permutacion i nyjeve dhe një prag t.
Nyjet eliminohen sipas permutacionit; fqinjët "pasardhës" të secilës nyje bashkohen në klikë.
Torso = n - t nyjet e fundit, gjerësia = outdegree maksimal brenda torsos.
Objektivat: torso sa më e madhe (t i vogël) dhe gjerësi sa më e vogël.

Përdorimi:
    python torso.py easy sa 20 2000          # grafi, algoritmi (hc | sa | ils | ne), ndërtime GRASP, vlerësime
    python torso.py compare medium 20 3000   # krahason të katër; ruan dorëzimin e më të mirit
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_WIDTH = 500       # sipas rregullave: nëse ndonjë hap ka outdegree > 500, zgjidhja nuk vlen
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
    """Sa më i madh aq më mirë: hypervolume i të gjitha pikave (W[t], t) të permutacionit,
    me pikë referimi (n, n), pra Σ_t (n - W[t]). Termi i vogël dytësor (< 1) preferon
    permutacionet me më pak nyje me outdegree të lartë. Permutacioni me ndonjë outdegree > 500
    nuk vlen (-inf)."""
    degree = out_degrees(perm, adj)
    widths = width_per_threshold(degree)
    n = len(degree)
    if widths[0] > MAX_WIDTH:
        return -math.inf, widths, degree
    return sum(n - w for w in widths) - sum(d ** 3 for d in degree) / (n ** 4 + 1), widths, degree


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
    if widths[0] > MAX_WIDTH:                                  # zgjidhje e pavlefshme
        return
    for t, w in enumerate(widths):
        if (t == 0 or widths[t - 1] != w) and (w not in front or t < front[w][0]):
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
    """Hypervolume si te ESA: objektivat (gjerësia, t) minimizohen, pika e referimit është (n, n).
    Çdo pikë (w, t) mbulon drejtkëndëshin [w, n] x [t, n]; HV = sipërfaqja e bashkimit."""
    points = sorted((t, w) for t, w, *_ in points)
    return sum((next_t - t) * (n - w)
               for (t, w), next_t in zip(points, [p[0] for p in points[1:]] + [n]))


def choose_20(points, n):
    """Lejohen 20 vektorë: hiq një nga një pikën që humb më pak hypervolume."""
    points = list(points)
    while len(points) > 20:
        loss = [hypervolume(points, n) - hypervolume(points[:k] + points[k + 1:], n) for k in range(len(points))]
        points.pop(loss.index(min(loss)))
    return points


def grasp(adj, constructions, rng, front):
    """GRASP: disa ndërtime të randomizuara Min-Degree; kthen renditjen më të mirë."""
    best = min_degree_order(adj)
    best_score, widths, _ = score(best, adj)
    update_front(front, best, widths)
    for _ in range(constructions):
        perm = min_degree_order(adj, rng, alpha=3)
        perm_score, widths, _ = score(perm, adj)
        update_front(front, perm, widths)
        if perm_score > best_score:
            best, best_score = perm, perm_score
    return best


def local_search(adj, start, iterations, rng, front, accept):
    """Skema e përbashkët e local search: gjenero një fqinj, vlerësoje dhe vendos me
    funksionin accept(delta) nëse bëhet zgjidhja aktuale. Kthen zgjidhjen më të mirë."""
    current = start
    current_score, widths, degree = score(current, adj)
    best, best_score = current, current_score
    for _ in range(iterations):
        candidate = neighbour(current, degree, rng)
        candidate_score, widths, candidate_degree = score(candidate, adj)
        update_front(front, candidate, widths)
        if accept(candidate_score - current_score):
            current, current_score, degree = candidate, candidate_score, candidate_degree
            if current_score > best_score:
                best, best_score = current, current_score
    return best, best_score


def hill_climbing(adj, start, iterations, rng, front):
    """Hill Climbing: pranohen vetëm fqinjët që nuk e përkeqësojnë zgjidhjen."""
    return local_search(adj, start, iterations, rng, front, lambda delta: delta >= 0)


def simulated_annealing(adj, start, iterations, rng, front, temperature=20.0, final_temperature=0.5):
    """Simulated Annealing: përkeqësimet pranohen me probabilitet e^(delta/T); T ulet gradualisht."""
    cooling = (final_temperature / temperature) ** (1 / max(1, iterations))

    def accept(delta):
        nonlocal temperature
        temperature *= cooling
        return delta >= 0 or rng.random() < math.exp(delta / temperature)

    return local_search(adj, start, iterations, rng, front, accept)


def iterated_local_search(adj, start, iterations, rng, front, inner=200, kicks=10):
    """Iterated Local Search: perturbim (disa lëvizje të rastit) + Hill Climbing,
    pranohet rezultati nëse nuk është më i keq se zgjidhja më e mirë."""
    best, best_score = hill_climbing(adj, start, inner, rng, front)
    for _ in range(iterations // inner - 1):
        perturbed = best
        degree = score(best, adj)[2]
        for _ in range(kicks):
            perturbed = neighbour(perturbed, degree, rng)
        candidate, candidate_score = hill_climbing(adj, perturbed, inner, rng, front)
        if candidate_score >= best_score:
            best, best_score = candidate, candidate_score
    return best, best_score


def vertex_features(adj):
    """Veçoritë e çdo nyje: shkalla dhe shkalla mesatare/min/max e fqinjëve (të standardizuara)."""
    degree = [len(a) for a in adj]
    raw = []
    for v, neighbours in enumerate(adj):
        nd = [degree[u] for u in neighbours] or [0]
        raw.append([degree[v], sum(nd) / len(nd), min(nd), max(nd)])
    columns = list(zip(*raw))
    means = [sum(c) / len(c) for c in columns]
    stds = [(sum((x - m) ** 2 for x in c) / len(c)) ** 0.5 or 1 for c, m in zip(columns, means)]
    return [[(x - m) / sd for x, m, sd in zip(row, means, stds)] for row in raw]


def network_order(weights, features, hidden=4):
    """Rrjet neural i vogël (4 hyrje -> 4 neurone tanh -> 1 dalje) i jep çdo nyje një vlerë;
    permutacioni = nyjet të renditura sipas kësaj vlere."""
    k = len(features[0])
    w1, w2 = weights[:hidden * k], weights[hidden * k:]

    def value(f):
        return sum(w2[h] * math.tanh(sum(w1[h * k + i] * f[i] for i in range(k))) for h in range(hidden))

    return sorted(range(len(features)), key=lambda v: value(features[v]))


def neuroevolution(adj, evaluations, rng, front, population=12, elite=3, sigma=0.3, hidden=4):
    """Neuroevolution: evoluohen peshat e rrjetit neural (jo permutacioni direkt).
    Çdo gjeneratë ruhen 'elite' rrjetet më të mira dhe pjesa tjetër krijohet duke
    shtuar zhurmë Gaussiane në peshat e tyre (mutacion)."""
    features = vertex_features(adj)
    size = hidden * len(features[0]) + hidden

    def fitness(weights):
        perm = network_order(weights, features, hidden)
        value, widths, _ = score(perm, adj)
        update_front(front, perm, widths)
        return value

    networks = [[rng.gauss(0, 1) for _ in range(size)] for _ in range(population)]
    ranked = sorted(((fitness(w), w) for w in networks), key=lambda x: x[0], reverse=True)
    used = population
    while used + population - elite <= evaluations:
        parents = [w for _, w in ranked[:elite]]
        children = [[x + rng.gauss(0, sigma) for x in rng.choice(parents)] for _ in range(population - elite)]
        ranked = sorted(ranked[:elite] + [(fitness(w), w) for w in children], key=lambda x: x[0], reverse=True)
        used += population - elite
    return network_order(ranked[0][1], features, hidden)


ALGORITHMS = {
    "hc": ("Hill Climbing", hill_climbing),
    "sa": ("Simulated Annealing", simulated_annealing),
    "ils": ("Iterated Local Search", iterated_local_search),
    "ne": ("Neuroevolution", None),
}


def result_of(front, adj, graph):
    """Zgjedh 20 pikat, i verifikon dhe përgatit skedarin e dorëzimit."""
    n = len(adj)
    chosen = choose_20(pareto(front), n)
    for t, w, perm in chosen:                                  # kontroll i pavarur
        assert width_per_threshold(out_degrees(perm, adj))[t] == w
    submission = [{"decisionVector": [list(perm) + [t] for t, w, perm in chosen],
                   "problem": PROBLEM_ID[graph], "challenge": "spoc-3-torso-decompositions"}]
    return {"score": -hypervolume(chosen, n),                 # rezultati zyrtar i ESA: -HV
            "points": [{"size": n - t, "width": w} for t, w, _ in chosen], "submission": submission}


def compare(graph="easy", constructions=20, iterations=2000, seed=0, save=False):
    """Min-Degree dhe GRASP si pikë krahasimi; pastaj HC, SA, ILS (nga e njëjta zgjidhje GRASP)
    dhe Neuroevolution, të gjithë me të njëjtin numër vlerësimesh."""
    adj = load_graph(graph)
    n = len(adj)
    begin = time.perf_counter()
    base = min_degree_order(adj)
    base_front = {}
    update_front(base_front, base, score(base, adj)[1])
    grasp_front = {}
    start = grasp(adj, constructions, random.Random(seed), grasp_front)
    rows = [{"algorithm": "Min-Degree", "score": result_of(base_front, adj, graph)["score"], "seconds": 0},
            {"algorithm": "GRASP", "score": result_of(grasp_front, adj, graph)["score"],
             "seconds": round(time.perf_counter() - begin, 1)}]
    best = None
    for key, (name, algorithm) in ALGORITHMS.items():
        begin = time.perf_counter()
        if key == "ne":                                        # nis nga zero, pa GRASP
            front = {}
            neuroevolution(adj, iterations, random.Random(seed), front)
            label = name
        else:                                                  # nisin nga i njëjti arkiv GRASP
            front = dict(grasp_front)
            algorithm(adj, start, iterations, random.Random(seed), front)
            label = "GRASP + " + name
        result = result_of(front, adj, graph)
        rows.append({"algorithm": label, "score": result["score"], "seconds": round(time.perf_counter() - begin, 1)})
        if best is None or result["score"] < best["score"]:     # më negativ = më mirë
            best = dict(result, algorithm=label)
    if save:
        os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
        json.dump(best["submission"], open(os.path.join(HERE, "results", f"submission_{graph}.json"), "w"))
    return {"graph": graph, "n": n, "constructions": constructions, "iterations": iterations,
            "rows": rows, "best": best}


def run(graph="easy", algorithm="sa", constructions=20, iterations=2000, seed=0):
    """Ekzekuton një algoritëm: hc, sa, ils (pas GRASP) ose ne (Neuroevolution)."""
    adj = load_graph(graph)
    begin = time.perf_counter()
    rng = random.Random(seed)
    front = {}
    if algorithm == "ne":
        neuroevolution(adj, iterations, rng, front)
        label = "Neuroevolution"
    else:
        start = grasp(adj, constructions, rng, front)
        ALGORITHMS[algorithm][1](adj, start, iterations, rng, front)
        label = "GRASP + " + ALGORITHMS[algorithm][0]
    return dict(result_of(front, adj, graph), graph=graph, n=len(adj), algorithm=label,
                seconds=round(time.perf_counter() - begin, 1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "compare":
        graph = sys.argv[2] if len(sys.argv) > 2 else "easy"
        constructions = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        iterations = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
        result = compare(graph, constructions, iterations, save=True)
        print(f"Grafi {graph} (n={result['n']}): {constructions} ndërtime GRASP, "
              f"{iterations} vlerësime për secilin algoritëm")
        print(f"{'Algoritmi':32} {'Rezultati ESA':>14} {'Koha (s)':>9}")
        for row in result["rows"]:
            print(f"{row['algorithm']:32} {row['score']:14,} {row['seconds']:9}")
        best = result["best"]
        print(f"Më i miri: {best['algorithm']} -> results/submission_{graph}.json")
        print("Fronti (madhësia e torsos, gjerësia): " +
              ", ".join(f"({p['size']}, {p['width']})" for p in best["points"]))
    else:
        graph = sys.argv[1] if len(sys.argv) > 1 else "easy"
        algorithm = sys.argv[2] if len(sys.argv) > 2 else "sa"
        constructions = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        iterations = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
        result = run(graph, algorithm, constructions, iterations)
        print(f"Grafi {graph} (n={result['n']}): {result['algorithm']}, {result['seconds']} s, "
              f"rezultati ESA {result['score']:,}")
        print("Fronti (madhësia e torsos, gjerësia): " +
              ", ".join(f"({p['size']}, {p['width']})" for p in result["points"]))
