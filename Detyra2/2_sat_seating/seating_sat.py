"""
Ulja e 100 mysafirëve në 10 tavolina si problem SAT (me librarinë python-sat).

Variabla:  x(g, t) = TRUE  <=>  mysafiri g ulet në tavolinën t
Kufizimet (shih README.md për formulën e plotë):
  C1  çdo mysafir në të paktën një tavolinë
  C2  çdo mysafir në më së shumti një tavolinë
  C3  çdo tavolinë ka më së shumti 10 mysafirë
  C4  çiftet në konflikt nuk ulen bashkë
  C5  çiftet "bashkë" ulen në të njëjtën tavolinë
  C6  |meshkuj - femra| <= 3 në çdo tavolinë  <=>  meshkuj <= 6 dhe femra <= 6

Përdorimi:
    pip install python-sat
    python seating_sat.py
"""
import itertools
import json
import os

from pysat.card import CardEnc, EncType
from pysat.formula import CNF, IDPool
from pysat.solvers import Glucose3

HERE = os.path.dirname(os.path.abspath(__file__))


def build_formula(data):
    guests = [g["id"] for g in data["guests"]]
    tables = range(1, data["tables"] + 1)
    seats = data["seats"]
    pool = IDPool()
    x = lambda g, t: pool.id(("x", g, t))     # numri i variablës x(g, t)
    cnf = CNF()

    for g in guests:
        cnf.append([x(g, t) for t in tables])                         # C1
        for t1, t2 in itertools.combinations(tables, 2):
            cnf.append([-x(g, t1), -x(g, t2)])                        # C2

    for t in tables:                                                  # C3
        at_most = CardEnc.atmost([x(g, t) for g in guests], bound=seats,
                                 vpool=pool, encoding=EncType.seqcounter)
        cnf.extend(at_most.clauses)

    for a, b in data["conflicts"]:                                    # C4
        for t in tables:
            cnf.append([-x(a, t), -x(b, t)])

    for a, b in data["together"]:                                     # C5: x(a,t) <-> x(b,t)
        for t in tables:
            cnf.append([-x(a, t), x(b, t)])
            cnf.append([x(a, t), -x(b, t)])

    max_same = (seats + data["max_gender_diff"]) // 2                 # C6: (10 + 3) // 2 = 6
    for t in tables:
        for gender in ("M", "F"):
            group = [x(g["id"], t) for g in data["guests"] if g["gender"] == gender]
            at_most = CardEnc.atmost(group, bound=max_same, vpool=pool, encoding=EncType.seqcounter)
            cnf.extend(at_most.clauses)

    return cnf, x


def solve(path=os.path.join(HERE, "guests.json")):
    data = json.load(open(path))
    cnf, x = build_formula(data)
    cnf.to_file(os.path.join(HERE, "seating.cnf"))                   # formula në formatin DIMACS

    with Glucose3(bootstrap_with=cnf.clauses) as solver:
        if not solver.solve():
            return {"status": "UNSAT", "variables": cnf.nv, "clauses": len(cnf.clauses)}
        true_vars = {v for v in solver.get_model() if v > 0}

    gender = {g["id"]: g["gender"] for g in data["guests"]}
    tables = [[g for g in gender if x(g, t) in true_vars] for t in range(1, data["tables"] + 1)]
    check(tables, data)
    return {"status": "SAT", "variables": cnf.nv, "clauses": len(cnf.clauses),
            "tables": [[{"id": g, "gender": gender[g]} for g in tab] for tab in tables]}


def check(tables, data):
    """Kontrollon që zgjidhja plotëson të gjitha kushtet."""
    where = {g: t for t, tab in enumerate(tables) for g in tab}
    gender = {g["id"]: g["gender"] for g in data["guests"]}
    assert len(where) == len(gender) == sum(len(tab) for tab in tables)
    for tab in tables:
        men = sum(gender[g] == "M" for g in tab)
        assert len(tab) <= data["seats"] and abs(men - (len(tab) - men)) <= data["max_gender_diff"]
    assert all(where[a] != where[b] for a, b in data["conflicts"])
    assert all(where[a] == where[b] for a, b in data["together"])


if __name__ == "__main__":
    result = solve()
    print(f"{result['status']}: {result['variables']} variabla, {result['clauses']} klauzola "
          f"(formula u ruajt në seating.cnf)")
    for i, tab in enumerate(result.get("tables", []), 1):
        men = sum(g["gender"] == "M" for g in tab)
        print(f"Tavolina {i:2}: {men}M/{len(tab) - men}F  " + ", ".join(g["id"] for g in tab))
