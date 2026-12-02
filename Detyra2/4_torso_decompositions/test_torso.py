"""Teste: vlerësuesi i shpejtë (bitset) kundrejt implementimit naiv dhe shembullit zyrtar."""
import random
from torso import degrees, width_profile, naive_width, torso_fitness, hypervolume, Archive
import sys

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# shembulli nga README zyrtar: x=[0,1,2,4,5,3,6,8,9,7,6] => madhësia 4, gjerësia 2
edges = [(0,1),(0,2),(1,6),(2,8),(3,8),(3,9),(4,5),(4,6),(4,7)]
adj = [set() for _ in range(10)]
for u, v in edges:
    adj[u].add(v); adj[v].add(u)
assert torso_fitness([0,1,2,4,5,3,6,8,9,7,6], adj) == (4, 2), torso_fitness([0,1,2,4,5,3,6,8,9,7,6], adj)

rng = random.Random(0)
for it in range(300):
    n = rng.randint(2, 40)
    adj = [set() for _ in range(n)]
    for _ in range(rng.randint(1, 4 * n)):
        u, v = rng.sample(range(n), 2)
        adj[u].add(v); adj[v].add(u)
    perm = list(range(n)); rng.shuffle(perm)
    W = width_profile(degrees(perm, adj))
    for t in range(n):
        assert W[t] == naive_width(perm, t, adj), (it, t)
assert hypervolume([(0, 3), (5, 1)], 10, R=4) == 5 * 1 + 5 * 3
print("Të gjitha testet kaluan.")
