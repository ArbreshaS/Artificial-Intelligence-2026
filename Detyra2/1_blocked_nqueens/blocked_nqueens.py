"""
Blocked N-Queens me A* (A Star)
================================

Formulimi si problem kërkimi (complete-state formulation)
---------------------------------------------------------
* Gjendja: tuple `cols` me gjatësi N; `cols[r]` është kolona e mbretëreshës në rreshtin r.
  Çdo rresht ka saktësisht një mbretëreshë (kjo kërkohet nga çdo zgjidhje valide,
  sepse N mbretëresha në N rreshta pa konflikt rreshti => një për rresht).
  Asnjë mbretëreshë nuk vendoset kurrë në një katror të bllokuar.
* Gjendja fillestare: për çdo rresht zgjedhim rastësisht (me seed) një kolonë të lirë.
* Veprimi: lëviz mbretëreshën e rreshtit r në një kolonë tjetër c (jo e bllokuar).
* Kostoja e hapit: 1  =>  g(n) = numri i lëvizjeve të bëra.
* Gjendja qëllim: asnjë çift mbretëreshash nuk sulmohet (kolonë / diagonale).

A* gjen numrin MINIMAL të lëvizjeve nga gjendja fillestare deri te një zgjidhje,
nëse heuristika është admissible.

Heuristikat (pika 2 e detyrës)
------------------------------
Për çdo "vijë" (kolonë, diagonale r-c, anti-diagonale r+c) le të jetë cnt numri i
mbretëreshave në të.
  h1  = numri i çifteve që sulmohen           = Σ C(cnt, 2)
  h2  = numri i mbretëreshave të sulmuara      (sa mbretëresha kanë së paku një sulmues)
  h3  = tepricat në vija (line excess)        = Σ max(0, cnt - 1)
        = Ec + Ed + Ea  (teprica në kolona + diagonale + anti-diagonale)

Heuristika admissible e propozuar (pika 3)
------------------------------------------
  h_adm = max(Ec, Ed, Ea)

Pse është admissible: një lëvizje e zhvendos VETËM NJË mbretëreshë. Ajo largohet nga
saktësisht një kolonë, një diagonale dhe një anti-diagonale, prandaj secila nga Ec, Ed, Ea
mund të ulet me së shumti 1 për lëvizje. Qëllimi ka Ec = Ed = Ea = 0, pra duhen të paktën
max(Ec, Ed, Ea) lëvizje  =>  h_adm(n) <= h*(n).
Për më tepër |h_adm(n) - h_adm(n')| <= 1 = c(n, n'), pra është edhe konsistente (monotone).

h1, h2, h3 NUK janë admissible (shih eksperimentin `verify` në README): një lëvizje e vetme
mund të zgjidhë shumë çifte (h1), shumë mbretëresha (h2) ose deri në 3 teprica (h3).
Nga h3 del direkt edhe kufiri ceil(h3/3) (admissible), por max(Ec,Ed,Ea) >= ceil(h3/3)
gjithmonë, pra h_adm e dominon.

Përdorimi
---------
    python blocked_nqueens.py solve instances/example4.lp --heuristic adm
    python blocked_nqueens.py experiment            # krahasimi i heuristikave
    python blocked_nqueens.py verify --n 6          # kontrolli empirik i admissibility
    python blocked_nqueens.py generate --n 8 --density 0.15 --seed 1 > instances/n8.lp
"""
from __future__ import annotations

import argparse
import heapq
import itertools
import math
import random
import re
import sys
import time
from collections import Counter, deque

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Instanca: leximi / gjenerimi (formati ASP i garës: num(i). block(i,j).)
# ---------------------------------------------------------------------------


def parse_instance(text: str):
    """Kthen (N, blocked) ku blocked është set me (rresht, kolonë) 0-indeksuar."""
    nums = [int(x) for x in re.findall(r"num\(\s*(\d+)\s*\)", text)]
    blocks = re.findall(r"block\(\s*(\d+)\s*,\s*(\d+)\s*\)", text)
    n = max(nums) if nums else 0
    blocked = {(int(i) - 1, int(j) - 1) for i, j in blocks}
    return n, blocked


def to_asp(n, blocked):
    lines = [" ".join(f"num({i})." for i in range(1, n + 1))]
    lines.append(" ".join(f"block({i + 1},{j + 1})." for i, j in sorted(blocked)))
    return "\n".join(lines) + "\n"


def solution_to_asp(cols):
    return " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(cols))


def random_solution(n, rng):
    """Një zgjidhje e rastit e N-Queens klasik (backtracking me renditje të rastit)."""
    cols, used_c, used_d, used_a = [], set(), set(), set()

    def bt(r):
        if r == n:
            return True
        order = list(range(n))
        rng.shuffle(order)
        for c in order:
            if c in used_c or (r - c) in used_d or (r + c) in used_a:
                continue
            cols.append(c); used_c.add(c); used_d.add(r - c); used_a.add(r + c)
            if bt(r + 1):
                return True
            cols.pop(); used_c.discard(c); used_d.discard(r - c); used_a.discard(r + c)
        return False

    if not bt(0):
        raise ValueError(f"N-Queens nuk ka zgjidhje për N={n}")
    return cols


def generate_instance(n, density, seed):
    """Gjeneron instancë të zgjidhshme: fsheh një zgjidhje dhe bllokon katrorë të tjerë."""
    rng = random.Random(seed)
    hidden = random_solution(n, rng)
    free_cells = [(r, c) for r in range(n) for c in range(n) if hidden[r] != c]
    k = int(round(density * n * n))
    blocked = set(rng.sample(free_cells, min(k, len(free_cells))))
    return n, blocked


# ---------------------------------------------------------------------------
# Heuristikat
# ---------------------------------------------------------------------------


def line_counts(cols, n):
    col = Counter(cols)
    dia = Counter(r - c for r, c in enumerate(cols))
    anti = Counter(r + c for r, c in enumerate(cols))
    return col, dia, anti


def excess(counter):
    return sum(v - 1 for v in counter.values() if v > 1)


def h_pairs(cols, n):          # h1
    return sum(v * (v - 1) // 2 for cnt in line_counts(cols, n) for v in cnt.values())


def h_attacked(cols, n):       # h2
    col, dia, anti = line_counts(cols, n)
    return sum(1 for r, c in enumerate(cols)
               if col[c] > 1 or dia[r - c] > 1 or anti[r + c] > 1)


def h_excess(cols, n):         # h3
    return sum(excess(cnt) for cnt in line_counts(cols, n))


def h_admissible(cols, n):     # propozimi (pika 3)
    return max(excess(cnt) for cnt in line_counts(cols, n))


def h_excess_div3(cols, n):    # kufi tjetër admissible, i dominuar nga h_admissible
    return math.ceil(h_excess(cols, n) / 3)


HEURISTICS = {
    "pairs": ("h1: çiftet që sulmohen", h_pairs),
    "attacked": ("h2: mbretëresha të sulmuara", h_attacked),
    "excess": ("h3: teprica në vija", h_excess),
    "excess3": ("ceil(h3/3) (admissible)", h_excess_div3),
    "adm": ("h_adm = max(Ec,Ed,Ea) (admissible)", h_admissible),
}


def is_goal(cols, n):
    return h_excess(cols, n) == 0


# ---------------------------------------------------------------------------
# A*
# ---------------------------------------------------------------------------


def initial_state(n, blocked, seed):
    rng = random.Random(seed)
    cols = []
    for r in range(n):
        free = [c for c in range(n) if (r, c) not in blocked]
        if not free:
            raise ValueError(f"Rreshti {r + 1} është tërësisht i bllokuar: nuk ka zgjidhje")
        cols.append(rng.choice(free))
    return tuple(cols)


def successors(cols, n, free_by_row):
    for r in range(n):
        cur = cols[r]
        for c in free_by_row[r]:
            if c != cur:
                yield cols[:r] + (c,) + cols[r + 1:], (r, cur, c)


def astar(n, blocked, start, h, weight=1.0, max_expansions=500_000, time_limit=60.0):
    """A* standard (weight=1). Me weight>1 bëhet Weighted A*.

    Kthen dict me: path (lista e lëvizjeve), goal, expanded, generated, time, status.
    """
    free_by_row = [[c for c in range(n) if (r, c) not in blocked] for r in range(n)]
    t0 = time.perf_counter()
    tie = itertools.count()
    h0 = h(start, n)
    open_heap = [(weight * h0, h0, next(tie), start)]
    g_best = {start: 0}
    parent = {start: (None, None)}
    closed = set()
    expanded = generated = 0

    while open_heap:
        f, hv, _, s = heapq.heappop(open_heap)
        if s in closed:
            continue
        g = g_best[s]
        if is_goal(s, n):
            path = []
            cur = s
            while parent[cur][0] is not None:
                prev, move = parent[cur]
                path.append(move)
                cur = prev
            path.reverse()
            return dict(status="ok", goal=s, path=path, cost=g, expanded=expanded,
                        generated=generated, time=time.perf_counter() - t0)
        closed.add(s)
        expanded += 1
        if expanded >= max_expansions or time.perf_counter() - t0 > time_limit:
            return dict(status="limit", goal=None, path=None, cost=None, expanded=expanded,
                        generated=generated, time=time.perf_counter() - t0)
        for nxt, move in successors(s, n, free_by_row):
            ng = g + 1
            if nxt in closed and ng >= g_best.get(nxt, math.inf):
                continue
            if ng < g_best.get(nxt, math.inf):
                g_best[nxt] = ng
                parent[nxt] = (s, move)
                hn = h(nxt, n)
                generated += 1
                closed.discard(nxt)  # rihapje nëse heuristika s'është konsistente
                heapq.heappush(open_heap, (ng + weight * hn, hn, next(tie), nxt))
    return dict(status="unsolvable", goal=None, path=None, cost=None, expanded=expanded,
                generated=generated, time=time.perf_counter() - t0)


def validate(cols, n, blocked):
    assert len(cols) == n
    assert all((r, c) not in blocked for r, c in enumerate(cols)), "mbretëreshë në katror të bllokuar"
    assert len(set(cols)) == n, "konflikt kolone"
    assert len({r - c for r, c in enumerate(cols)}) == n, "konflikt diagonale"
    assert len({r + c for r, c in enumerate(cols)}) == n, "konflikt anti-diagonale"
    return True


def board_str(cols, n, blocked):
    rows = []
    for r in range(n):
        rows.append(" ".join("Q" if cols[r] == c else ("#" if (r, c) in blocked else ".")
                             for c in range(n)))
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# Kontrolli empirik i admissibility: llogarit h* me BFS të kundërt nga të gjitha qëllimet
# ---------------------------------------------------------------------------


def exact_costs(n, blocked):
    free_by_row = [[c for c in range(n) if (r, c) not in blocked] for r in range(n)]
    states = list(itertools.product(*free_by_row))
    dist = {}
    q = deque()
    for s in states:
        if is_goal(s, n):
            dist[s] = 0
            q.append(s)
    while q:  # graf i padrejtuar me kosto 1 => BFS
        s = q.popleft()
        for nxt, _ in successors(s, n, free_by_row):
            if nxt not in dist:
                dist[nxt] = dist[s] + 1
                q.append(nxt)
    return dist


def verify(n, density, seed):
    n, blocked = generate_instance(n, density, seed)
    print(f"Instanca: N={n}, katrorë të bllokuar={len(blocked)}")
    dist = exact_costs(n, blocked)
    print(f"Gjendje gjithsej: {len(dist)}, zgjidhje (h*=0): {sum(1 for v in dist.values() if v == 0)}")
    print(f"{'heuristika':38s} {'shkelje h>h*':>14s} {'%':>7s} {'max(h-h*)':>10s} {'mesatarja h/h*':>15s}")
    for key, (name, h) in HEURISTICS.items():
        viol = 0
        worst = 0
        ratio_sum = 0.0
        cnt = 0
        for s, hs in dist.items():
            hv = h(s, n)
            if hv > hs:
                viol += 1
                worst = max(worst, hv - hs)
            if hs > 0:
                ratio_sum += hv / hs
                cnt += 1
        print(f"{name:38s} {viol:14d} {100 * viol / len(dist):6.2f}% {worst:10d} {ratio_sum / cnt:15.3f}")


# ---------------------------------------------------------------------------
# Eksperimenti krahasues
# ---------------------------------------------------------------------------


def experiment(sizes, seeds, density, max_exp, time_limit):
    keys = list(HEURISTICS)
    print(f"{'N':>3} {'seed':>4} {'h0':>4} | " + " | ".join(f"{k:^24s}" for k in keys))
    print(f"{'':>13}| " + " | ".join(f"{'kosto':>6}{'zgjeruar':>10}{'kohë(s)':>8}" for _ in keys))
    totals = {k: [0, 0, 0.0, 0] for k in keys}  # kosto, zgjeruar, kohë, të zgjidhura
    for n in sizes:
        for seed in seeds:
            n_, blocked = generate_instance(n, density, seed)
            start = initial_state(n, blocked, seed + 1000)
            row = []
            for k in keys:
                res = astar(n, blocked, start, HEURISTICS[k][1], max_expansions=max_exp,
                            time_limit=time_limit)
                if res["status"] == "ok":
                    validate(res["goal"], n, blocked)
                    totals[k][0] += res["cost"]; totals[k][1] += res["expanded"]
                    totals[k][2] += res["time"]; totals[k][3] += 1
                    row.append(f"{res['cost']:>6}{res['expanded']:>10}{res['time']:>8.2f}")
                else:
                    row.append(f"{'-':>6}{res['expanded']:>10}{res['time']:>8.2f}")
            print(f"{n:>3} {seed:>4} {h_admissible(start, n):>4} | " + " | ".join(row))
            sys.stdout.flush()
    print("\nPërmbledhje:")
    for k in keys:
        c, e, t, s = totals[k]
        print(f"  {HEURISTICS[k][0]:38s} të zgjidhura={s:3d}  kosto totale={c:5d}  "
              f"nyje të zgjeruara={e:9d}  kohë={t:7.2f}s")


# ---------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("solve", help="zgjidh një instancë (formati ASP)")
    s.add_argument("instance")
    s.add_argument("--heuristic", choices=HEURISTICS, default="adm")
    s.add_argument("--weight", type=float, default=1.0, help="w>1 => Weighted A*")
    s.add_argument("--seed", type=int, default=0, help="seed për gjendjen fillestare")
    s.add_argument("--max-expansions", type=int, default=2_000_000)

    g = sub.add_parser("generate", help="gjenero instancë të zgjidhshme")
    g.add_argument("--n", type=int, default=8)
    g.add_argument("--density", type=float, default=0.15)
    g.add_argument("--seed", type=int, default=1)

    e = sub.add_parser("experiment", help="krahaso heuristikat")
    e.add_argument("--sizes", type=int, nargs="+", default=[6, 7, 8, 9, 10])
    e.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    e.add_argument("--density", type=float, default=0.15)
    e.add_argument("--max-expansions", type=int, default=100_000)
    e.add_argument("--time-limit", type=float, default=60.0)

    v = sub.add_parser("verify", help="kontrollo admissibility me h* të saktë (N i vogël)")
    v.add_argument("--n", type=int, default=6)
    v.add_argument("--density", type=float, default=0.15)
    v.add_argument("--seed", type=int, default=1)

    a = ap.parse_args()
    if a.cmd == "solve":
        with open(a.instance) as fh:
            n, blocked = parse_instance(fh.read())
        start = initial_state(n, blocked, a.seed)
        print(f"N={n}, të bllokuara={len(blocked)}, heuristika={HEURISTICS[a.heuristic][0]}")
        print("Gjendja fillestare:\n" + board_str(start, n, blocked) + "\n")
        res = astar(n, blocked, start, HEURISTICS[a.heuristic][1], weight=a.weight,
                    max_expansions=a.max_expansions, time_limit=3600)
        if res["status"] != "ok":
            print(f"Pa zgjidhje ({res['status']}), nyje të zgjeruara: {res['expanded']}")
            return 1
        validate(res["goal"], n, blocked)
        for r, c_old, c_new in res["path"]:
            print(f"  lëviz mbretëreshën e rreshtit {r + 1}: kolona {c_old + 1} -> {c_new + 1}")
        print(f"\nZgjidhja (kosto={res['cost']}, zgjeruar={res['expanded']}, "
              f"gjeneruar={res['generated']}, kohë={res['time']:.3f}s):")
        print(board_str(res["goal"], n, blocked))
        print("\n" + solution_to_asp(res["goal"]))
    elif a.cmd == "generate":
        n, blocked = generate_instance(a.n, a.density, a.seed)
        sys.stdout.write(to_asp(n, blocked))
    elif a.cmd == "experiment":
        experiment(a.sizes, a.seeds, a.density, a.max_expansions, a.time_limit)
    elif a.cmd == "verify":
        verify(a.n, a.density, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
