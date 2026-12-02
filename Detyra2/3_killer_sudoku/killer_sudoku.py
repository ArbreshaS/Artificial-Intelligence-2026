"""
Killer Sudoku me Constraint Programming (CSP)
=============================================

Modeli CSP
----------
* Variablat:  X[r][c], r, c ∈ {0..8}  (81 variabla, një për çdo qelizë)
* Domenet:    D(X[r][c]) = {1..9}
* Kufizimet:
    1. AllDifferent për çdo rresht        (9 kufizime)
    2. AllDifferent për çdo kolonë        (9 kufizime)
    3. AllDifferent për çdo kuti 3x3      (9 kufizime)
    4. Për çdo kafaz (cage) K me shumë s: AllDifferent(K)  dhe  Σ_{x ∈ K} x = s

Zgjidhësi (i shkruar nga zero, pa librari)
------------------------------------------
* Backtracking search me:
  - MRV (Minimum Remaining Values) për zgjedhjen e variablës, tie-break me degree heuristic
  - LCV (Least Constraining Value) opsionale për renditjen e vlerave
  - Forward Checking: pas çdo caktimi hiqet vlera nga fqinjët
  - Propagim i kufizimeve deri në pikë fikse (Arc consistency për kufizimet):
      * naked singles (domen me 1 vlerë -> hiqet nga fqinjët)
      * hidden singles (vlera që mund të shkojë vetëm në një qelizë të njësisë)
      * kufizimi i shumës: për kafazin me k qeliza dhe shumë s, domenet kufizohen në unionin e
        kombinimeve {d1<...<dk} me Σ = s që janë ende të mundshme me domenet aktuale
        (generalized arc consistency për kufizimin sum+alldiff të kafazit)
* Domenet ruhen si bitmask (bit d = vlera d është e mundshme) për shpejtësi.

Përdorimi
---------
    python killer_sudoku.py solve puzzles/p1.json
    python killer_sudoku.py solve puzzles/p1.json --mode fc      # vetëm forward checking
    python killer_sudoku.py compare puzzles/*.json               # krahasim i niveleve të propagimit
    python killer_sudoku.py generate --seed 3 > puzzles/gen3.json

Formati i enigmës (JSON): {"cages": [{"sum": 15, "cells": [[1,1],[1,2]]}, ...]}  (rresht, kolonë 1..9)
Ose formati "grid": 9 rreshta me shkronja që tregojnë kafazin + "sums": {"a": 15, ...}
(i përshtatshëm për ta kopjuar enigmën nga sudoku.com/killer me dorë).
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
import time

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ALL = 0b1111111110  # bitat 1..9


def bits(mask):
    return [d for d in range(1, 10) if mask >> d & 1]


def popcount(m):
    return bin(m).count("1")


# ---------------------------------------------------------------------------
# Modeli
# ---------------------------------------------------------------------------


class KillerSudoku:
    def __init__(self, cages):
        self.cages = []
        seen = set()
        for cg in cages:
            cells = [(r - 1) * 9 + (c - 1) for r, c in cg["cells"]]
            for x in cells:
                if x in seen:
                    raise ValueError(f"qeliza {divmod(x, 9)} në dy kafaze")
                seen.add(x)
            self.cages.append((cg["sum"], cells))
        if len(seen) != 81:
            raise ValueError(f"kafazet mbulojnë {len(seen)} qeliza, jo 81")
        total = sum(s for s, _ in self.cages)
        if total != 405:
            raise ValueError(f"shuma e kafazeve është {total}, duhet 405")
        # njësitë alldiff: rreshta, kolona, kuti
        self.units = [[r * 9 + c for c in range(9)] for r in range(9)]
        self.units += [[r * 9 + c for r in range(9)] for c in range(9)]
        self.units += [[(br + i) * 9 + bc + j for i in range(3) for j in range(3)]
                       for br in (0, 3, 6) for bc in (0, 3, 6)]
        self.peers = [set() for _ in range(81)]
        for u in self.units:
            for x in u:
                self.peers[x].update(y for y in u if y != x)
        self.cage_of = [None] * 81
        for k, (_, cells) in enumerate(self.cages):
            for x in cells:
                self.cage_of[x] = k
                self.peers[x].update(y for y in cells if y != x)  # kafazi është edhe alldiff
        self.peers = [sorted(p) for p in self.peers]
        # kombinimet e lejuara për çdo kafaz (bitmask i shifrave)
        self.combos = []
        for s, cells in self.cages:
            cs = [sum(1 << d for d in comb) for comb in itertools.combinations(range(1, 10), len(cells))
                  if sum(comb) == s]
            if not cs:
                raise ValueError(f"kafaz me {len(cells)} qeliza dhe shumë {s} është i pamundur")
            self.combos.append(cs)


# ---------------------------------------------------------------------------
# Zgjidhësi
# ---------------------------------------------------------------------------


class Stats:
    def __init__(self):
        self.nodes = 0
        self.backtracks = 0


def propagate(p, dom, level, changed):
    """Propagim deri në pikë fikse. level: 'bt' (asgjë), 'fc', 'full'. Kthen False në kontradiktë."""
    if level == "bt":
        return True
    queue = list(changed)
    while True:
        while queue:
            x = queue.pop()
            if popcount(dom[x]) == 1:            # naked single / forward checking
                v = dom[x]
                for y in p.peers[x]:
                    if dom[y] & v:
                        dom[y] &= ~v
                        if not dom[y]:
                            return False
                        if popcount(dom[y]) == 1 or level == "full":
                            queue.append(y)
        if level == "fc":
            # forward checking për kufizimin e shumës: kufij min/max nga domenet
            for s, cells in p.cages:
                lo = sum(min(bits(dom[x])) for x in cells)
                hi = sum(max(bits(dom[x])) for x in cells)
                if not lo <= s <= hi:
                    return False
            return True
        progress = False
        # kufizimi i shumës së kafazit (GAC mbi kombinimet)
        for k, (s, cells) in enumerate(p.cages):
            union_ok = 0
            any_ok = False
            for comb in p.combos[k]:
                if not all(dom[x] & comb for x in cells):
                    continue
                # kontroll i shpejtë: a mund të caktohen qelizat në shifra të ndryshme brenda comb?
                if not _matching(cells, dom, comb):
                    continue
                any_ok = True
                union_ok |= comb
            if not any_ok:
                return False
            for x in cells:
                nd = dom[x] & union_ok
                if nd != dom[x]:
                    if not nd:
                        return False
                    dom[x] = nd
                    queue.append(x)
                    progress = True
        # hidden singles në rreshta/kolona/kuti
        for u in p.units:
            for d in range(1, 10):
                b = 1 << d
                where = [x for x in u if dom[x] & b]
                if not where:
                    return False
                if len(where) == 1 and dom[where[0]] != b:
                    dom[where[0]] = b
                    queue.append(where[0])
                    progress = True
        if not progress and not queue:
            return True


def _matching(cells, dom, comb):
    """A ekziston caktim bijektiv qeliza -> shifra të comb, në përputhje me domenet?"""
    digits = bits(comb)
    match = {}

    def try_cell(x, seen):
        for d in digits:
            if dom[x] >> d & 1 and d not in seen:
                seen.add(d)
                if d not in match or try_cell(match[d], seen):
                    match[d] = x
                    return True
        return False

    return all(try_cell(x, set()) for x in cells)


def consistent_assignment(p, dom, x, v):
    """Për nivelin 'bt' (backtracking i thjeshtë): kontrollo kufizimet me qelizat e caktuara."""
    b = 1 << v
    for y in p.peers[x]:
        if dom[y] == b:
            return False
    s, cells = p.cages[p.cage_of[x]]
    vals = [v] + [bits(dom[y])[0] for y in cells if y != x and popcount(dom[y]) == 1]
    total = sum(vals)
    remaining = len(cells) - len(vals)
    if remaining == 0:
        return total == s
    # kufij të thjeshtë për qelizat e mbetura
    lo = sum(range(1, remaining + 1))
    hi = sum(range(9, 9 - remaining, -1))
    return total + lo <= s <= total + hi


def select_var(p, dom):
    """MRV, tie-break: degree (sa fqinjë të pacaktuar ka)."""
    best, best_key = None, None
    for x in range(81):
        n = popcount(dom[x])
        if n > 1:
            key = (n, -sum(1 for y in p.peers[x] if popcount(dom[y]) > 1))
            if best_key is None or key < best_key:
                best, best_key = x, key
                if n == 2:
                    break
    return best


def order_values(p, dom, x, lcv):
    vals = bits(dom[x])
    if not lcv:
        return vals
    # LCV: vlerat që eliminojnë më pak opsione te fqinjët vijnë të parat
    return sorted(vals, key=lambda v: sum(1 for y in p.peers[x] if dom[y] >> v & 1))


def solve(p, level="full", lcv=False, max_solutions=1, time_limit=120.0):
    st = Stats()
    t0 = time.perf_counter()
    sols = []
    dom0 = [ALL] * 81
    for k, (s, cells) in enumerate(p.cages):        # konsistenca fillestare e kafazeve
        u = 0
        for c in p.combos[k]:
            u |= c
        for x in cells:
            dom0[x] &= u
    if level == "bt":
        dom0 = [ALL] * 81
    elif not propagate(p, dom0, level, range(81)):
        return sols, st, time.perf_counter() - t0

    def rec(dom):
        if time.perf_counter() - t0 > time_limit:
            raise TimeoutError
        st.nodes += 1
        x = select_var(p, dom) if level != "bt" else next((i for i in range(81) if popcount(dom[i]) > 1), None)
        if x is None:
            sols.append([bits(d)[0] for d in dom])
            return len(sols) >= max_solutions
        for v in order_values(p, dom, x, lcv):
            if level == "bt" and not consistent_assignment(p, dom, x, v):
                continue
            nd = dom[:]
            nd[x] = 1 << v
            if propagate(p, nd, level, [x]):
                if rec(nd):
                    return True
            st.backtracks += 1
        return False

    try:
        rec(dom0)
    except TimeoutError:
        pass
    return sols, st, time.perf_counter() - t0


def check(p, grid):
    for u in p.units:
        assert sorted(grid[x] for x in u) == list(range(1, 10))
    for s, cells in p.cages:
        vals = [grid[x] for x in cells]
        assert len(set(vals)) == len(vals) and sum(vals) == s
    return True


# ---------------------------------------------------------------------------
# Hyrje / dalje
# ---------------------------------------------------------------------------


def load(path):
    with open(path) as fh:
        data = json.load(fh)
    if "grid" in data:   # formati me shkronja
        groups = {}
        for r, line in enumerate(data["grid"]):
            for c, ch in enumerate(line.replace(" ", "")):
                groups.setdefault(ch, []).append([r + 1, c + 1])
        data["cages"] = [{"sum": data["sums"][k], "cells": v} for k, v in groups.items()]
    return KillerSudoku(data["cages"]), data


def render(p, grid):
    """Shfaq zgjidhjen me kufijtë e kafazeve dhe shumat."""
    label = {}
    for s, cells in p.cages:
        label[min(cells)] = s
    out = []
    for r in range(9):
        if r % 3 == 0:
            out.append("+-------+-------+-------+")
        row = "|"
        for c in range(9):
            row += f" {grid[r * 9 + c]}"
            if c % 3 == 2:
                row += " |"
        out.append(row)
    out.append("+-------+-------+-------+")
    return "\n".join(out)


def render_cages(p):
    names = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%&*+=?"
    grid = [""] * 81
    for k, (_, cells) in enumerate(p.cages):
        for x in cells:
            grid[x] = names[k]
    lines = [" ".join(grid[r * 9:(r + 1) * 9]) for r in range(9)]
    sums = ", ".join(f"{names[k]}={s}" for k, (s, _) in enumerate(p.cages))
    return "\n".join(lines) + "\nShumat: " + sums


def generate(seed, hard=False):
    """Gjeneron enigmë me zgjidhje unike: rrjetë e rastit + kafaze të rastit, pastaj ndan
    kafazet derisa zgjidhja të jetë unike."""
    rng = random.Random(seed)
    # rrjetë e plotë e rastit
    base = [[(3 * (r % 3) + r // 3 + c) % 9 + 1 for c in range(9)] for r in range(9)]
    digits = list(range(1, 10)); rng.shuffle(digits)
    rows = [g * 3 + i for g in rng.sample(range(3), 3) for i in rng.sample(range(3), 3)]
    cols = [g * 3 + i for g in rng.sample(range(3), 3) for i in rng.sample(range(3), 3)]
    sol = [digits[base[r][c] - 1] for r in rows for c in cols]
    # kafaze me rritje të rastit, pa shifra të përsëritura brenda kafazit
    unassigned = set(range(81))
    cages = []
    while unassigned:
        start = rng.choice(sorted(unassigned))
        size = rng.choice([3, 4, 4, 5, 5, 6, 6] if hard else [2, 2, 3, 3, 3, 4, 4, 5])
        cells = [start]; unassigned.discard(start); used = {sol[start]}
        while len(cells) < size:
            frontier = [y for x in cells for y in (x - 9, x + 9, x - 1 if x % 9 else -1, x + 1 if x % 9 < 8 else -1)
                        if 0 <= y < 81 and y in unassigned and sol[y] not in used]
            if not frontier:
                break
            y = rng.choice(frontier)
            cells.append(y); unassigned.discard(y); used.add(sol[y])
        cages.append(cells)

    def as_json(cgs):
        return [{"sum": sum(sol[x] for x in cs), "cells": [[x // 9 + 1, x % 9 + 1] for x in sorted(cs)]}
                for cs in cgs]

    while True:
        p = KillerSudoku(as_json(cages))
        sols, _, _ = solve(p, "full", max_solutions=2)
        if len(sols) == 1:
            return {"source": f"gjeneruar, seed={seed}, hard={hard}", "cages": as_json(cages), "solution": sol}
        # ndaj kafazin më të madh ku dy zgjidhjet ndryshojnë
        diff = {x for x in range(81) if sols[0][x] != sols[1][x]}
        cand = [k for k, cs in enumerate(cages) if len(cs) > 1 and diff & set(cs)]
        k = max(cand, key=lambda k: len(cages[k]))
        cs = cages.pop(k)
        cut = len(cs) // 2
        cages += [cs[:cut], cs[cut:]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("solve")
    s.add_argument("puzzle")
    s.add_argument("--mode", choices=["bt", "fc", "full"], default="full",
                   help="bt=backtracking i thjeshtë, fc=forward checking + MRV, full=propagim i plotë")
    s.add_argument("--lcv", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("puzzles", nargs="+")
    c.add_argument("--time-limit", type=float, default=60)
    g = sub.add_parser("generate")
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--hard", action="store_true", help="kafaze më të mëdha (më e vështirë)")
    a = ap.parse_args()

    if a.cmd == "generate":
        json.dump(generate(a.seed, a.hard), sys.stdout)
        return 0
    if a.cmd == "solve":
        p, data = load(a.puzzle)
        print(f"Enigma: {a.puzzle} ({len(p.cages)} kafaze)")
        print(render_cages(p) + "\n")
        sols, st, t = solve(p, a.mode, a.lcv, max_solutions=2)
        if not sols:
            print("Nuk ka zgjidhje.")
            return 1
        check(p, sols[0])
        print(render(p, sols[0]))
        uniq = "unike" if len(sols) == 1 else "JO unike (u gjetën të paktën 2)"
        print(f"\nZgjidhja u verifikua, është {uniq}. Nyje={st.nodes}, backtracks={st.backtracks}, kohë={t:.3f}s")
        if "solution" in data:
            print("Përputhet me zgjidhjen e njohur:", sols[0] == data["solution"])
        return 0
    if a.cmd == "compare":
        print(f"{'enigma':28s} {'mënyra':10s} {'nyje':>9s} {'backtracks':>11s} {'kohë(s)':>9s}  statusi")
        for path in a.puzzles:
            p, _ = load(path)
            for mode, lcv in (("bt", False), ("fc", False), ("full", False), ("full", True)):
                sols, st, t = solve(p, mode, lcv, max_solutions=1, time_limit=a.time_limit)
                ok = "ok" if sols and check(p, sols[0]) else "time-out"
                name = mode + ("+lcv" if lcv else "")
                print(f"{path.split('/')[-1]:28s} {name:10s} {st.nodes:9d} {st.backtracks:11d} {t:9.3f}  {ok}")
                sys.stdout.flush()
        return 0


if __name__ == "__main__":
    sys.exit(main())
