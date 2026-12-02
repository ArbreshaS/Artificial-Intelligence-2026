"""
Ulja e mysafirëve në tavolina si problem SAT
============================================

Të dhënat: G mysafirë (100), T tavolina (10), S karrige për tavolinë (10),
gjinia e secilit mysafir, lista e çifteve që NUK mund të ulen bashkë (conflicts) dhe
lista e çifteve që DUHET të ulen bashkë (together).

Variablat boolean
-----------------
    x(g, t) = TRUE  <=>  mysafiri g ulet në tavolinën t        (G*T = 1000 variabla)
plus variabla ndihmëse s(.,.) për kodimin e kufizimeve të kardinalitetit (sequential counter).

Formula F = C1 ∧ C2 ∧ C3 ∧ C4 ∧ C5 ∧ C6 (në CNF)
-----------------------------------------------
C1  Çdo mysafir në të paktën një tavolinë:      ∀g:  ∨_t x(g,t)
C2  Çdo mysafir në më së shumti një tavolinë:  ∀g ∀t<t':  ¬x(g,t) ∨ ¬x(g,t')
C3  Kapaciteti: ∀t:  Σ_g x(g,t) <= S          (AtMost-S, sequential counter i Sinz-it)
    Meqë G = T*S, C1+C2+C3 detyrojnë saktësisht S mysafirë për tavolinë.
C4  Konfliktet: ∀(a,b) ∈ conflicts ∀t:  ¬x(a,t) ∨ ¬x(b,t)
C5  Bashkë:     ∀(a,b) ∈ together  ∀t:  (¬x(a,t) ∨ x(b,t)) ∧ (x(a,t) ∨ ¬x(b,t))   [x(a,t) <-> x(b,t)]
C6  Gjinia: ∀t:  |M_t - F_t| <= 3,  ku M_t = Σ_{g mashkull} x(g,t), F_t = Σ_{g femër} x(g,t).
    Meqë M_t + F_t = S = 10:  |2·M_t - 10| <= 3  <=>  4 <= M_t <= 6  <=>  M_t <= 6 ∧ F_t <= 6.
    Prandaj C6:  ∀t:  AtMost-6(meshkujt në t) ∧ AtMost-6(femrat në t).
    (Rasti i përgjithshëm: M_t <= floor((S+D)/2) dhe F_t <= floor((S+D)/2), me D = 3.)

Opsionale (vetëm për shpejtësi, nuk e ndryshon plotësueshmërinë):
C7  Thyerja e simetrisë: tavolinat janë të njëjta, prandaj mysafiri i parë vendoset në tavolinën 1.

Sequential counter AtMost-k(x1..xn) [Sinz 2005], variablat s(i,j) = "ndër x1..xi ka >= j TRUE":
    ¬x1 ∨ s(1,1);   ¬s(1,j) për 1<j<=k
    për 1<i<n:  ¬xi ∨ s(i,1);  ¬s(i-1,1) ∨ s(i,1);
                ¬xi ∨ ¬s(i-1,j-1) ∨ s(i,j);  ¬s(i-1,j) ∨ s(i,j)   (1<j<=k)
                ¬xi ∨ ¬s(i-1,k)
    ¬xn ∨ ¬s(n-1,k)
    => O(n·k) klauzola dhe variabla, në vend të C(n, k+1) klauzolave të kodimit naiv.

Përdorimi
---------
    python seating_sat.py generate --seed 1 > instances/party1.json
    python seating_sat.py solve instances/party1.json --dimacs out/party1.cnf
    python seating_sat.py solve instances/party1.json --solver minisat   # nëse e keni minisat
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import shutil
import subprocess
import sys
import time

from cdcl import CDCLSolver

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")



class CNF:
    def __init__(self):
        self.num_vars = 0
        self.clauses = []
        self.groups = {}   # emri i grupit të kufizimeve -> numri i klauzolave

    def new_var(self):
        self.num_vars += 1
        return self.num_vars

    def add(self, clause, group):
        self.clauses.append(list(clause))
        self.groups[group] = self.groups.get(group, 0) + 1

    def at_most_k(self, xs, k, group):
        """Sequential counter (Sinz 2005)."""
        n = len(xs)
        if k >= n:
            return
        if k == 0:
            for x in xs:
                self.add([-x], group)
            return
        s = [[self.new_var() for _ in range(k)] for _ in range(n - 1)]
        self.add([-xs[0], s[0][0]], group)
        for j in range(1, k):
            self.add([-s[0][j]], group)
        for i in range(1, n - 1):
            self.add([-xs[i], s[i][0]], group)
            self.add([-s[i - 1][0], s[i][0]], group)
            for j in range(1, k):
                self.add([-xs[i], -s[i - 1][j - 1], s[i][j]], group)
                self.add([-s[i - 1][j], s[i][j]], group)
            self.add([-xs[i], -s[i - 1][k - 1]], group)
        self.add([-xs[n - 1], -s[n - 2][k - 1]], group)

    def to_dimacs(self, comments=()):
        out = [f"c {c}" for c in comments]
        out.append(f"p cnf {self.num_vars} {len(self.clauses)}")
        out += [" ".join(map(str, c)) + " 0" for c in self.clauses]
        return "\n".join(out) + "\n"


def encode(inst, symmetry_breaking=True):
    G = len(inst["guests"])
    T, S, D = inst["tables"], inst["seats"], inst.get("max_gender_diff", 3)
    ids = [g["id"] for g in inst["guests"]]
    idx = {gid: i for i, gid in enumerate(ids)}
    cnf = CNF()
    x = [[cnf.new_var() for _ in range(T)] for _ in range(G)]   # x[g][t]

    for g in range(G):                                            # C1, C2
        cnf.add([x[g][t] for t in range(T)], "C1 të paktën një tavolinë")
        for t1, t2 in itertools.combinations(range(T), 2):
            cnf.add([-x[g][t1], -x[g][t2]], "C2 më së shumti një tavolinë")
    for t in range(T):                                            # C3
        cnf.at_most_k([x[g][t] for g in range(G)], S, "C3 kapaciteti i tavolinës")
    for a, b in inst["conflicts"]:                                # C4
        for t in range(T):
            cnf.add([-x[idx[a]][t], -x[idx[b]][t]], "C4 konfliktet")
    for a, b in inst["together"]:                                 # C5
        for t in range(T):
            cnf.add([-x[idx[a]][t], x[idx[b]][t]], "C5 bashkë")
            cnf.add([x[idx[a]][t], -x[idx[b]][t]], "C5 bashkë")
    limit = (S + D) // 2                                          # C6
    males = [i for i, g in enumerate(inst["guests"]) if g["gender"] == "M"]
    females = [i for i, g in enumerate(inst["guests"]) if g["gender"] == "F"]
    for t in range(T):
        cnf.at_most_k([x[g][t] for g in males], limit, "C6 gjinia")
        cnf.at_most_k([x[g][t] for g in females], limit, "C6 gjinia")
    if symmetry_breaking:                                         # C7
        cnf.add([x[0][0]], "C7 thyerja e simetrisë")
    return cnf, x


def decode(model, x, inst):
    true = {v for v in model if v > 0}
    tables = [[] for _ in range(inst["tables"])]
    for g, row in enumerate(x):
        for t, v in enumerate(row):
            if v in true:
                tables[t].append(inst["guests"][g]["id"])
    return tables


def verify(tables, inst):
    gender = {g["id"]: g["gender"] for g in inst["guests"]}
    where = {}
    for t, tab in enumerate(tables):
        for g in tab:
            assert g not in where, f"{g} në dy tavolina"
            where[g] = t
    assert set(where) == set(gender), "jo të gjithë mysafirët janë ulur"
    D = inst.get("max_gender_diff", 3)
    for t, tab in enumerate(tables):
        assert len(tab) <= inst["seats"], f"tavolina {t + 1} ka {len(tab)} > {inst['seats']}"
        m = sum(gender[g] == "M" for g in tab)
        assert abs(m - (len(tab) - m)) <= D, f"tavolina {t + 1}: dallim gjinie {m} vs {len(tab) - m}"
    for a, b in inst["conflicts"]:
        assert where[a] != where[b], f"konflikt: {a}, {b}"
    for a, b in inst["together"]:
        assert where[a] == where[b], f"duhet bashkë: {a}, {b}"
    return True


def run_external(cnf, solver):
    path = "/tmp/_seating.cnf"
    with open(path, "w") as fh:
        fh.write(cnf.to_dimacs())
    out = subprocess.run([solver, path, "/tmp/_seating.out"], capture_output=True, text=True)
    with open("/tmp/_seating.out") as fh:
        res = fh.read().split()
    if res[0] != "SAT":
        return False, None
    return True, [int(v) for v in res[1:] if v != "0"]


def generate(seed, n_conflicts=250, n_together=25, G=100, T=10, S=10, D=3):
    """Gjeneron instancë të zgjidhshme duke fshehur një zgjidhje."""
    rng = random.Random(seed)
    ids = [f"M{i}" for i in range(1, G + 1)]
    genders = ["M"] * (G // 2) + ["F"] * (G - G // 2)
    rng.shuffle(genders)
    # ulje e fshehur që respekton gjininë
    men = [g for g, s in zip(ids, genders) if s == "M"]
    women = [g for g, s in zip(ids, genders) if s == "F"]
    rng.shuffle(men); rng.shuffle(women)
    hidden = [men[t * (len(men) // T):(t + 1) * (len(men) // T)] +
              women[t * (len(women) // T):(t + 1) * (len(women) // T)] for t in range(T)]
    table_of = {g: t for t, tab in enumerate(hidden) for g in tab}
    together, conflicts = set(), set()
    while len(together) < n_together:
        a, b = rng.sample(hidden[rng.randrange(T)], 2)
        together.add(tuple(sorted((a, b), key=lambda s: int(s[1:]))))
    while len(conflicts) < n_conflicts:
        a, b = rng.sample(ids, 2)
        if table_of[a] != table_of[b]:
            conflicts.add(tuple(sorted((a, b), key=lambda s: int(s[1:]))))
    return {
        "tables": T, "seats": S, "max_gender_diff": D,
        "guests": [{"id": g, "gender": s} for g, s in zip(ids, genders)],
        "conflicts": sorted(conflicts), "together": sorted(together),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--conflicts", type=int, default=250)
    g.add_argument("--together", type=int, default=25)
    s = sub.add_parser("solve")
    s.add_argument("instance")
    s.add_argument("--dimacs", help="ruaj formulën CNF në këtë skedar")
    s.add_argument("--solver", default="builtin", help="'builtin' ose emri i një solver-i DIMACS (p.sh. minisat)")
    s.add_argument("--no-symmetry", action="store_true")
    a = ap.parse_args()

    if a.cmd == "generate":
        json.dump(generate(a.seed, a.conflicts, a.together), sys.stdout, indent=1)
        return 0

    with open(a.instance) as fh:
        inst = json.load(fh)
    t0 = time.perf_counter()
    cnf, x = encode(inst, symmetry_breaking=not a.no_symmetry)
    print(f"Formula: {cnf.num_vars} variabla ({len(x) * len(x[0])} x(g,t) + "
          f"{cnf.num_vars - len(x) * len(x[0])} ndihmëse), {len(cnf.clauses)} klauzola")
    for grp, cnt in cnf.groups.items():
        print(f"   {grp:32s} {cnt:7d} klauzola")
    if a.dimacs:
        with open(a.dimacs, "w") as fh:
            fh.write(cnf.to_dimacs([f"seating SAT: {a.instance}", "x(g,t) = g*T + t + 1 (0-indeksuar)"]))
        print(f"DIMACS u ruajt në {a.dimacs}")
    t1 = time.perf_counter()
    # Kontroll paraprak me numërim: nëse ka më shumë meshkuj (ose femra) se T*floor((S+D)/2),
    # formula është UNSAT. Këtë rast CDCL e ka shumë të vështirë (është problem i tipit
    # pigeonhole, që kërkon prova eksponenciale me rezolucion), prandaj e kapim këtu.
    limit = (inst["seats"] + inst.get("max_gender_diff", 3)) // 2
    for sex in ("M", "F"):
        cnt = sum(g["gender"] == sex for g in inst["guests"])
        if cnt > inst["tables"] * limit:
            print(f"UNSAT (me numërim): {cnt} persona të gjinisë {sex} > {inst['tables']}·{limit} vende të lejuara.")
            return 0
    if a.solver == "builtin":
        solver = CDCLSolver(cnf.num_vars, cnf.clauses)
        sat, model = solver.solve()
        stats = f"konflikte={solver.conflicts}, vendime={solver.decisions}"
    else:
        if not shutil.which(a.solver):
            print(f"Solver-i '{a.solver}' nuk u gjet"); return 2
        sat, model = run_external(cnf, a.solver)
        stats = a.solver
    t2 = time.perf_counter()
    print(f"Kodimi: {t1 - t0:.2f}s, zgjidhja: {t2 - t1:.2f}s ({stats})")
    if not sat:
        print("UNSAT: nuk ekziston ulje që plotëson kushtet.")
        return 0
    tables = decode(model, x, inst)
    verify(tables, inst)
    gender = {g["id"]: g["gender"] for g in inst["guests"]}
    print("SAT: zgjidhja u verifikua (të gjitha kushtet plotësohen)\n")
    for t, tab in enumerate(tables):
        m = sum(gender[g] == "M" for g in tab)
        print(f"Tavolina {t + 1:2d} ({m}M/{len(tab) - m}F): {', '.join(tab)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
