"""
SpOC 3 – Torso Decompositions me algoritme metaheuristike (Local Search)
=======================================================================

Problemi (ESA ACT, GECCO 2024)
------------------------------
Jepet graf i padrejtuar G me n nyje. Vektori i vendimit është x = [p_1..p_n, t]:
një permutacion i nyjeve dhe një prag t ∈ {0..n-1}.
* Permutacioni orienton çdo brinjë {u,v} si (u,v) nëse u del para v.
* Skanohet permutacioni nga e majta në të djathtë; për çdo nyje u, të gjithë fqinjët e saj
  "dalës" (që vijnë pas u) bashkohen në klikë (shtohen brinjët që mungojnë = fill-in).
* Torso = n - t nyjet e fundit;  madhësia = n - t;  gjerësia = outdegree maksimal në torso.
Dy objektiva:  min t (=> max madhësia e torsos)   dhe   min gjerësia.
Cilësia e frontit Pareto (deri në 20 vektorë) matet me hypervolume.

Vlerësimi i shpejtë (O(n · n/64) me bitset)
-------------------------------------------
Nuk ka nevojë të shtohen të gjitha brinjët e klikës. Kur eliminohet u me bashkësinë dalëse
O(u), mjafton të kalohet O(u) \\ {v} te nyja v ∈ O(u) që del e para në permutacion:
    out[v] |= out[u] \\ {v}
(kjo është struktura e "elimination tree" nga faktorizimi simbolik i Cholesky).
Kur v të eliminohet më vonë, klika mbi O(u) krijohet në mënyrë transitive.
Bashkësitë ruhen si numra të plotë Python (bitset sipas pozicionit), prandaj:
    v = biti më i ulët, union = OR, outdegree = bit_count().

Nga një permutacion i vetëm marrim menjëherë gjerësinë për ÇDO t:
    W[t] = max_{i >= t} deg[i]   (maksimumi i prapashtesës)
pra një permutacion jep një kurbë të tërë trade-off (t, W[t]).

Funksioni objektiv për local search
-----------------------------------
    A(π) = Σ_{t=0}^{n-1} (R - min(W_π[t], R)),   R = 501
që është hypervolume-i i kurbës së plotë të π me pikë referimi (n, R). Maksimizohet.

Metaheuristikat
---------------
* Zgjidhje fillestare greedy: Min-Degree, Min-Fill (heuristika klasike të treewidth), BFS, e rastit.
* Hill Climbing (first improvement) me fqinjësi "insert" dhe "swap".
* Simulated Annealing (pranon përkeqësime me probabilitet exp(Δ/T), ftohje gjeometrike).
* Iterated Local Search (perturbim i fortë + hill climbing, pranim "better-or-equal").
* Arkivi i Pareto-s: ruan çdo pikë jo-të-dominuar (t, w) të parë gjatë kërkimit, me permutacionin e saj.
* Në fund zgjidhen ≤ 20 pika që maksimizojnë hypervolume-in (programim dinamik, optimal në 2D).
"""
from __future__ import annotations

import json
import math
import random
import time
from collections import deque

R_WIDTH = 501  # sipas rregullave: gjerësitë > 500 vlerësohen si 501

if hasattr(int, "bit_count"):          # Python >= 3.10
    def _popcount(m):
        return m.bit_count()
else:                                  # përputhshmëri me Python më të vjetër
    def _popcount(m):
        return bin(m).count("1")


# ---------------------------------------------------------------------------
# Grafi
# ---------------------------------------------------------------------------


def load_graph(path):
    edges = []
    n = 0
    with open(path) as fh:
        for line in fh:
            parts = line.split()
            if len(parts) < 2 or parts[0].startswith(("c", "p", "#")):
                continue
            u, v = int(parts[0]), int(parts[1])
            if u != v:
                edges.append((u, v))
                n = max(n, u + 1, v + 1)
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return n, adj


# ---------------------------------------------------------------------------
# Vlerësimi
# ---------------------------------------------------------------------------


def degrees(perm, adj):
    """deg[i] = outdegree i nyjes në pozicionin i (përfshirë brinjët e shtuara)."""
    n = len(perm)
    pos = [0] * n
    for i, v in enumerate(perm):
        pos[v] = i
    out = [0] * n
    for i, v in enumerate(perm):
        m = 0
        for w in adj[v]:
            pw = pos[w]
            if pw > i:
                m |= 1 << pw
        out[i] = m
    deg = [0] * n
    for i in range(n):
        m = out[i]
        if m:
            deg[i] = _popcount(m)
            low = m & -m
            j = low.bit_length() - 1
            out[j] |= m ^ low
        out[i] = 0
    return deg


def width_profile(deg):
    """W[t] = max(deg[t:]) për çdo t."""
    n = len(deg)
    W = [0] * n
    cur = 0
    for i in range(n - 1, -1, -1):
        if deg[i] > cur:
            cur = deg[i]
        W[i] = cur
    return W


def area(W, R=R_WIDTH):
    return sum(R - min(w, R) for w in W)


def evaluate(perm, adj, with_deg=False):
    """Kthen (vlera, W[, deg]). vlera = area(W) - s, ku 0 <= s < 1 është term dytësor
    që thyen "pllajat" (plateaus): mes dy permutacioneve me të njëjtin profil W preferohet
    ai me shkallë të larta më të pakta (Σ deg^3 i normalizuar)."""
    deg = degrees(perm, adj)
    W = width_profile(deg)
    n = len(deg)
    sec = sum(d * d * d for d in deg) / (n * (R_WIDTH + 1) ** 3 + 1)
    val = area(W) - min(sec, 0.999999)
    return (val, W, deg) if with_deg else (val, W)


def torso_fitness(x, adj):
    """Për një vektor x = [p_1..p_n, t] kthen (madhësia, gjerësia) si te UDP-ja zyrtare."""
    perm, t = x[:-1], x[-1]
    n = len(perm)
    assert sorted(perm) == list(range(n)), "nuk është permutacion"
    assert 0 <= t < n
    W = width_profile(degrees(perm, adj))
    return n - t, min(W[t], R_WIDTH)


def naive_width(perm, t, adj):
    """Implementim i drejtpërdrejtë (me shtim eksplicit të brinjëve), për testim."""
    n = len(perm)
    pos = {v: i for i, v in enumerate(perm)}
    g = [set(a) for a in adj]
    widths = []
    for u in perm:
        outs = [w for w in g[u] if pos[w] > pos[u]]
        for a in outs:
            for b in outs:
                if a != b:
                    g[a].add(b)
        widths.append(len(outs))
    return max(widths[t:]) if t < n else 0


# ---------------------------------------------------------------------------
# Fronti Pareto dhe hypervolume
# ---------------------------------------------------------------------------


def front_points(W):
    """Pikat jo-të-dominuara (t, w) të një profili: t-ja më e vogël për çdo gjerësi."""
    pts = []
    n = len(W)
    for t in range(n):
        if t == 0 or W[t] < W[t - 1]:
            pts.append((t, W[t]))
    return pts


def hypervolume(points, n, R=R_WIDTH):
    """HV 2D për min(t), min(w) me pikë referimi (n, R)."""
    pts = sorted(set((t, min(w, R)) for t, w in points))
    hv, best_w = 0, R
    # sweep sipas t: për çdo shirit [t_i, t_{i+1}) lartësia është R - min(w deri tani)
    for i, (t, w) in enumerate(pts):
        best_w = min(best_w, w)
        t_next = pts[i + 1][0] if i + 1 < len(pts) else n
        hv += (t_next - t) * (R - best_w)
    return hv


class Archive:
    """Arkivi i pikave jo-të-dominuara: për çdo gjerësi w ruhet t-ja minimale dhe permutacioni."""

    def __init__(self, n):
        self.n = n
        self.best = {}   # w -> (t, perm)

    def add(self, perm, W):
        changed = False
        snap = None
        for t, w in front_points(W):
            if w > R_WIDTH:
                continue
            cur = self.best.get(w)
            if cur is None or t < cur[0]:
                if snap is None:
                    snap = list(perm)
                self.best[w] = (t, snap)
                changed = True
        if changed:
            self._prune()
        return changed

    def _prune(self):
        keep = {}
        best_t = math.inf
        for w in sorted(self.best):
            t, p = self.best[w]
            if t < best_t:
                keep[w] = (t, p)
                best_t = t
        self.best = keep

    def points(self):
        return sorted((t, w) for w, (t, _) in self.best.items())

    def hv(self):
        return hypervolume(self.points(), self.n)

    def select(self, k=20):
        """Zgjedh ≤ k pika që maksimizojnë HV (DP optimal për 2D)."""
        pts = sorted(((t, w, p) for w, (t, p) in self.best.items()), key=lambda z: z[0])
        m = len(pts)
        if m <= k:
            return pts
        n, R = self.n, R_WIDTH
        # pts sipas t rritëse => w zbritëse. Nëse zgjedhim i1<i2<..<ij, HV = Σ (t_{next}-t_i)(R-w_i)
        # dp[j][i] = HV maksimal i kontributeve para pikës i, me pikën i të zgjedhur si e j-ta
        NEG = -1
        dp = [[NEG] * m for _ in range(k + 1)]
        par = [[-1] * m for _ in range(k + 1)]
        for i in range(m):
            dp[1][i] = 0
        for j in range(2, k + 1):
            for i in range(m):
                best, arg = NEG, -1
                ti = pts[i][0]
                for h in range(i):
                    if dp[j - 1][h] < 0:
                        continue
                    val = dp[j - 1][h] + (ti - pts[h][0]) * (R - pts[h][1])
                    if val > best:
                        best, arg = val, h
                dp[j][i], par[j][i] = best, arg
        best_val, bj, bi = NEG, -1, -1
        for j in range(1, k + 1):
            for i in range(m):
                if dp[j][i] >= 0:
                    val = dp[j][i] + (n - pts[i][0]) * (R - pts[i][1])
                    if val > best_val:
                        best_val, bj, bi = val, j, i
        chosen = []
        while bi >= 0:
            chosen.append(pts[bi])
            bi = par[bj][bi]
            bj -= 1
        return chosen[::-1]


# ---------------------------------------------------------------------------
# Zgjidhje fillestare (greedy)
# ---------------------------------------------------------------------------


def min_degree_order(adj, rng=None, fill=False, alpha=0.0):
    """Eliminim greedy: zgjidh nyjen me shkallën (ose fill-in) minimale në grafin e eliminimit.
    alpha > 0 => version i randomizuar (GRASP): çelësi është deg + U(0, alpha), pra zgjidhet
    rastësisht një nyje nga lista e kandidatëve me shkallë <= min + alpha (afërsisht)."""
    n = len(adj)
    g = [set(a) for a in adj]
    alive = set(range(n))
    order = []
    import heapq
    if not fill:
        def key(v):
            return len(g[v]) + (alpha * rng.random() if (rng and alpha) else 0)

        heap = [(key(v), rng.random() if rng else 0, len(g[v]), v) for v in range(n)]
        heapq.heapify(heap)
        while heap:
            _, _, d, v = heapq.heappop(heap)
            if v not in alive or d != len(g[v]):
                continue
            order.append(v)
            alive.discard(v)
            nb = g[v]
            for a in nb:
                g[a].discard(v)
            nbl = list(nb)
            for i, a in enumerate(nbl):
                before = len(g[a])
                g[a].update(nbl[:i]); g[a].update(nbl[i + 1:])
                g[a].discard(a)
                heapq.heappush(heap, (key(a), rng.random() if rng else 0, len(g[a]), a))
            g[v] = set()
        return order
    # min-fill: numri i brinjëve që mungojnë në fqinjësi (më i shtrenjtë)

    def fill_of(v):
        nb = list(g[v])
        missing = 0
        for i, a in enumerate(nb):
            ga = g[a]
            for b in nb[i + 1:]:
                if b not in ga:
                    missing += 1
        return missing

    score = {v: fill_of(v) for v in range(n)}
    while alive:
        v = min(alive, key=lambda u: (score[u], len(g[u])))
        order.append(v)
        alive.discard(v)
        nb = list(g[v])
        for a in nb:
            g[a].discard(v)
        for i, a in enumerate(nb):
            for b in nb[i + 1:]:
                g[a].add(b); g[b].add(a)
        touched = set(nb)
        for a in nb:
            touched |= g[a]
        for u in touched:
            if u in alive:
                score[u] = fill_of(u)
        g[v] = set()
    return order


def bfs_order(adj, start=0):
    n = len(adj)
    seen = [False] * n
    order = []
    q = deque([start])
    seen[start] = True
    while q:
        v = q.popleft()
        order.append(v)
        for w in sorted(adj[v]):
            if not seen[w]:
                seen[w] = True
                q.append(w)
    order.reverse()  # gjethet e largëta së pari
    return order


# ---------------------------------------------------------------------------
# Fqinjësia (lëvizjet)
# ---------------------------------------------------------------------------


def neighbour(perm, rng, deg=None):
    """Kthen një kopje të modifikuar të permutacionit. Katër lloje lëvizjesh:
    insert lokal, insert i rastit, swap lokal dhe lëvizje e nyjes "bottleneck"."""
    n = len(perm)
    p = perm[:]
    r = rng.random()
    if r < 0.35:                                  # insert lokal (zhvendosje ≤ 50 pozicione)
        i = rng.randrange(n)
        j = min(n - 1, max(0, i + rng.randint(-50, 50)))
        v = p.pop(i); p.insert(j, v)
    elif r < 0.50:                                # insert i rastit kudo
        i, j = rng.randrange(n), rng.randrange(n)
        v = p.pop(i); p.insert(j, v)
    elif r < 0.70:                                # swap lokal
        i = rng.randrange(n)
        j = min(n - 1, max(0, i + rng.randint(-20, 20)))
        p[i], p[j] = p[j], p[i]
    else:                                         # bottleneck: nyje me outdegree maksimal
        if deg is None:
            i = rng.randrange(n)
        else:
            cand = [rng.randrange(n) for _ in range(16)]
            i = max(cand, key=lambda k: deg[k])
            if rng.random() < 0.5:                # ose vetë maksimumi global
                mx = max(deg)
                tops = [k for k in range(n) if deg[k] == mx]
                i = rng.choice(tops)
        v = p.pop(i)
        j = rng.randrange(i, n) if rng.random() < 0.6 else rng.randrange(0, i + 1)
        p.insert(j, v)
    return p


# ---------------------------------------------------------------------------
# Algoritmet
# ---------------------------------------------------------------------------


def hill_climbing(perm, adj, archive, budget, rng, log=None):
    cur = list(perm)
    cur_val, W, deg = evaluate(cur, adj, True)
    archive.add(cur, W)
    for it in range(budget):
        cand = neighbour(cur, rng, deg)
        val, W, d = evaluate(cand, adj, True)
        archive.add(cand, W)
        if val >= cur_val:
            cur, cur_val, deg = cand, val, d
        if log is not None and it % 200 == 0:
            log.append((it, cur_val, archive.hv()))
    return cur, cur_val


def simulated_annealing(perm, adj, archive, budget, rng, T0=None, T_end=0.5, log=None):
    cur = list(perm)
    cur_val, W, deg = evaluate(cur, adj, True)
    archive.add(cur, W)
    best, best_val = cur[:], cur_val
    if T0 is None:   # kalibrim: përkeqësimi mesatar i 30 lëvizjeve të rastit
        diffs = []
        for _ in range(30):
            v, _ = evaluate(neighbour(cur, rng, deg), adj)
            if v < cur_val:
                diffs.append(cur_val - v)
        T0 = (sum(diffs) / len(diffs)) / 5 if diffs else 10.0
    alpha = (T_end / T0) ** (1.0 / max(1, budget))
    T = T0
    for it in range(budget):
        cand = neighbour(cur, rng, deg)
        val, W, dg = evaluate(cand, adj, True)
        archive.add(cand, W)
        d = val - cur_val
        if d >= 0 or rng.random() < math.exp(d / T):
            cur, cur_val, deg = cand, val, dg
            if cur_val > best_val:
                best, best_val = cur[:], cur_val
        T *= alpha
        if log is not None and it % 200 == 0:
            log.append((it, cur_val, archive.hv()))
    return best, best_val


def iterated_local_search(perm, adj, archive, budget, rng, inner=300, kick=10, log=None):
    best, best_val = hill_climbing(perm, adj, archive, inner, rng)
    used = inner
    while used < budget:
        p = best[:]
        for _ in range(kick):                      # perturbim: disa lëvizje të rastit
            p = neighbour(p, rng, degrees(p, adj))
        p, val = hill_climbing(p, adj, archive, inner, rng)
        used += inner + 1
        if val >= best_val:
            best, best_val = p, val
        if log is not None:
            log.append((used, best_val, archive.hv()))
    return best, best_val


def grasp(adj, archive, iterations, rng, alpha=3.0, log=None, evals_per_iter=1):
    """GRASP: ndërtim i randomizuar Min-Degree, i përsëritur; ruhet më i miri dhe arkivi."""
    best, best_val = None, -math.inf
    for it in range(iterations):
        p = min_degree_order(adj, random.Random(rng.random()), alpha=alpha)
        val, W = evaluate(p, adj)
        archive.add(p, W)
        if val > best_val:
            best, best_val = p, val
        if log is not None:
            log.append(((it + 1) * evals_per_iter, best_val, archive.hv()))
    return best, best_val


# ---------------------------------------------------------------------------
# Dorëzimi
# ---------------------------------------------------------------------------


def make_submission(chosen, problem):
    vectors = [list(map(int, p)) + [int(t)] for t, w, p in chosen]
    return [{"decisionVector": vectors, "problem": problem, "challenge": "spoc-3-torso-decompositions"}]


def save_json(obj, path):
    with open(path, "w") as fh:
        json.dump(obj, fh)
