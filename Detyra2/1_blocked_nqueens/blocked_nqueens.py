"""
Blocked N-Queens me A*

Gjendja:  cols[r] = kolona e mbretëreshës në rreshtin r (një mbretëreshë për rresht,
          asnjë në katror të bllokuar).
Veprimi:  zhvendos mbretëreshën e një rreshti në një kolonë tjetër të lirë (kosto 1).
Qëllimi:  asnjë konflikt në kolona ose diagonale.

Përdorimi:
    python blocked_nqueens.py instances/example4.lp adm     # heuristika: h1 | h2 | h3 | adm
    python blocked_nqueens.py compare
"""
import heapq
import os
import random
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- instanca

def read_instance(path):
    """Lexon formatin e garës ASP: num(1). ... num(N). block(i,j)."""
    text = open(path).read()
    n = max(int(x) for x in re.findall(r"num\((\d+)\)", text))
    blocked = {(int(i) - 1, int(j) - 1) for i, j in re.findall(r"block\((\d+),\s*(\d+)\)", text)}
    return n, blocked


def start_state(n, blocked, seed=0):
    """Gjendja fillestare: një kolonë e lirë e rastit për çdo rresht."""
    rng = random.Random(seed)
    return tuple(rng.choice([c for c in range(n) if (r, c) not in blocked]) for r in range(n))


# ---------------------------------------------------------------- heuristikat

def lines(cols):
    """Sa mbretëresha ka në çdo kolonë, diagonale dhe anti-diagonale."""
    return (Counter(cols),
            Counter(r - c for r, c in enumerate(cols)),
            Counter(r + c for r, c in enumerate(cols)))


def h1_pairs(cols):
    """h1: numri i çifteve që sulmohen."""
    return sum(k * (k - 1) // 2 for group in lines(cols) for k in group.values())


def h2_attacked(cols):
    """h2: numri i mbretëreshave që sulmohen nga të paktën një tjetër."""
    col, dia, anti = lines(cols)
    return sum(1 for r, c in enumerate(cols) if col[c] > 1 or dia[r - c] > 1 or anti[r + c] > 1)


def h3_excess(cols):
    """h3: mbretëreshat "e tepërta" në vija = E_col + E_diag + E_anti."""
    return sum(k - 1 for group in lines(cols) for k in group.values() if k > 1)


def h_admissible(cols):
    """Heuristika admissible: max(E_col, E_diag, E_anti).
    Një lëvizje ul secilën tepricë me më së shumti 1, pra duhen të paktën max lëvizje."""
    return max(sum(k - 1 for k in group.values() if k > 1) for group in lines(cols))


HEURISTICS = {
    "h1": ("h1 – çiftet që sulmohen", h1_pairs),
    "h2": ("h2 – mbretëresha të sulmuara", h2_attacked),
    "h3": ("h3 – teprica në vija", h3_excess),
    "adm": ("h_adm – max(E_col, E_diag, E_anti)", h_admissible),
}


# ---------------------------------------------------------------- A*

def astar(n, blocked, start, h, max_expanded=200000):
    """Kthen (lista e lëvizjeve, gjendja qëllim, nyje të zgjeruara) ose (None, None, nyje)."""
    free = [[c for c in range(n) if (r, c) not in blocked] for r in range(n)]
    open_list = [(h(start), 0, start)]          # (f, g, gjendja)
    g_best = {start: 0}
    parent = {start: None}
    expanded = 0
    while open_list:
        f, g, state = heapq.heappop(open_list)
        if g > g_best[state]:
            continue                            # hyrje e vjetër në heap
        if h3_excess(state) == 0:               # asnjë konflikt => qëllim
            goal, moves = state, []
            while parent[state]:                # rindërto rrugën nga qëllimi te fillimi
                state, move = parent[state]
                moves.append(move)
            return moves[::-1], goal, expanded
        expanded += 1
        if expanded > max_expanded:
            break
        for r in range(n):
            for c in free[r]:
                if c == state[r]:
                    continue
                nxt = state[:r] + (c,) + state[r + 1:]
                if g + 1 < g_best.get(nxt, float("inf")):
                    g_best[nxt] = g + 1
                    parent[nxt] = (state, (r, state[r], c))
                    heapq.heappush(open_list, (g + 1 + h(nxt), g + 1, nxt))
    return None, None, expanded


def solve(path, heuristic="adm", seed=0):
    n, blocked = read_instance(path)
    start = start_state(n, blocked, seed)
    moves, goal, expanded = astar(n, blocked, start, HEURISTICS[heuristic][1])
    return {"n": n, "blocked": sorted(blocked), "start": list(start), "heuristic": HEURISTICS[heuristic][0],
            "moves": moves, "goal": list(goal) if goal else None,
            "cost": len(moves) if moves is not None else None, "expanded": expanded,
            "asp": " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(goal)) if goal else None}


# (instanca, seed i gjendjes fillestare) për krahasimin e heuristikave
CASES = [("n8.lp", 2), ("n10.lp", 2), ("n10.lp", 8)]


def compare():
    """Krahason të katër heuristikat në të njëjtat instanca dhe gjendje fillestare."""
    rows = []
    for name, seed in CASES:
        for key in HEURISTICS:
            res = solve(os.path.join(HERE, "instances", name), key, seed)
            rows.append({"instance": f"{name} (seed {seed})", "heuristic": res["heuristic"],
                         "cost": res["cost"], "expanded": res["expanded"]})
    return rows


def board(n, blocked, cols):
    return "\n".join(" ".join("Q" if cols[r] == c else "#" if (r, c) in blocked else "."
                              for c in range(n)) for r in range(n))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "compare":
        print(f"{'instanca':18} {'heuristika':38} {'kosto':>6} {'nyje të zgjeruara':>18}")
        for row in compare():
            print(f"{row['instance']:18} {row['heuristic']:38} {row['cost']!s:>6} {row['expanded']:>18}")
    else:
        path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "instances", "example4.lp")
        res = solve(path, sys.argv[2] if len(sys.argv) > 2 else "adm")
        print(f"Heuristika: {res['heuristic']}")
        print("Fillimi:\n" + board(res["n"], set(map(tuple, res["blocked"])), res["start"]))
        for r, old, new in res["moves"]:
            print(f"  rreshti {r + 1}: kolona {old + 1} -> {new + 1}")
        print("Zgjidhja:\n" + board(res["n"], set(map(tuple, res["blocked"])), res["goal"]))
        print(f"Kosto = {res['cost']} lëvizje, nyje të zgjeruara = {res['expanded']}")
        print(res["asp"])
