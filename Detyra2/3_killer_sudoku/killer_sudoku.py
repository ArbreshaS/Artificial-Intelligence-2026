"""
Killer Sudoku me Constraint Programming (CSP)

Variablat:  81 qeliza (r, c)
Domenet:    {1, ..., 9}
Kufizimet:  AllDifferent në çdo rresht, kolonë dhe kuti 3x3;
            për çdo kafaz: AllDifferent dhe shuma e qelizave = shuma e kafazit.

Zgjidhësi: backtracking + MRV (variabla me domenin më të vogël) + forward checking.
Forward checking për kafazet: pas çdo caktimi, domenet e qelizave të kafazit kufizohen
në shifrat që i përkasin ndonjë kombinimi të vlefshëm (shifra të ndryshme me shumën e duhur).

Përdorimi:
    python killer_sudoku.py puzzles/puzzle1.json
"""
import itertools
import json
import sys
import time


def load(path):
    """Kafazet: lista e (shuma, [qelizat si (rresht, kolonë) 0..8])."""
    data = json.load(open(path))
    return [(cage["sum"], [(r - 1, c - 1) for r, c in cage["cells"]]) for cage in data["cages"]]


class KillerSudoku:
    def __init__(self, cages):
        self.cages = cages
        self.cage_of = {cell: i for i, (_, cells) in enumerate(cages) for cell in cells}
        # fqinjët: qelizat që duhet të kenë vlerë të ndryshme (rresht, kolonë, kuti, kafaz)
        self.peers = {}
        for r, c in itertools.product(range(9), range(9)):
            box = {(3 * (r // 3) + i, 3 * (c // 3) + j) for i in range(3) for j in range(3)}
            same = {(r, k) for k in range(9)} | {(k, c) for k in range(9)} | box
            same |= set(cages[self.cage_of[(r, c)]][1])
            self.peers[(r, c)] = same - {(r, c)}
        # kombinimet e shifrave të ndryshme që japin shumën e secilit kafaz
        self.combos = [[set(comb) for comb in itertools.combinations(range(1, 10), len(cells))
                        if sum(comb) == total] for total, cells in cages]
        self.nodes = 0

    def initial_domains(self):
        domains = {}
        for i, (_, cells) in enumerate(self.cages):
            possible = set().union(*self.combos[i])      # vetëm shifrat që shfaqen në kombinime
            for cell in cells:
                domains[cell] = set(possible)
        return domains

    def forward_check(self, domains, cell, value):
        """Cakton cell = value dhe heq vlerat e papajtueshme nga fqinjët.
        Nëse një qelizë mbetet me një vlerë të vetme, ajo caktohet dhe propagohet njësoj.
        Kthen False nëse ndonjë domen zbrazet (caktimi s'çon në zgjidhje)."""
        queue = [(cell, value)]
        while queue:
            cell, value = queue.pop()
            domains[cell] = {value}
            for p in self.peers[cell]:                       # AllDifferent
                if value in domains[p]:
                    domains[p] = domains[p] - {value}
                    if not domains[p]:
                        return False
                    if len(domains[p]) == 1:
                        queue.append((p, next(iter(domains[p]))))
            i = self.cage_of[cell]                           # shuma e kafazit
            cells = self.cages[i][1]
            fixed = {next(iter(domains[c])) for c in cells if len(domains[c]) == 1}
            valid = [comb for comb in self.combos[i]
                     if fixed <= comb and all(domains[c] & comb for c in cells)]
            if not valid:
                return False
            allowed = set().union(*valid)
            for c in cells:
                if not domains[c] <= allowed:
                    domains[c] = domains[c] & allowed
                    if not domains[c]:
                        return False
                    if len(domains[c]) == 1:
                        queue.append((c, next(iter(domains[c]))))
        return True

    def backtrack(self, domains):
        self.nodes += 1
        unassigned = [cell for cell in domains if len(domains[cell]) > 1]
        if not unassigned:
            return domains
        cell = min(unassigned, key=lambda c: len(domains[c]))    # MRV
        for value in sorted(domains[cell]):
            new_domains = {c: set(d) for c, d in domains.items()}
            if self.forward_check(new_domains, cell, value):
                result = self.backtrack(new_domains)
                if result:
                    return result
        return None

    def solve(self):
        domains = self.initial_domains()
        # caktimet që dalin menjëherë (qeliza me një vlerë të mundshme) propagohen në fillim
        for cell in list(domains):
            if len(domains[cell]) == 1 and not self.forward_check(domains, cell, next(iter(domains[cell]))):
                return None
        result = self.backtrack(domains)
        return [[next(iter(result[(r, c)])) for c in range(9)] for r in range(9)] if result else None


def check(grid, cages):
    """Verifikon rreshtat, kolonat, kutitë dhe kafazet."""
    digits = set(range(1, 10))
    assert all(set(row) == digits for row in grid)
    assert all({grid[r][c] for r in range(9)} == digits for c in range(9))
    assert all({grid[br + i][bc + j] for i in range(3) for j in range(3)} == digits
               for br in (0, 3, 6) for bc in (0, 3, 6))
    for total, cells in cages:
        values = [grid[r][c] for r, c in cells]
        assert sum(values) == total and len(set(values)) == len(values)


def solve_file(path):
    cages = load(path)
    puzzle = KillerSudoku(cages)
    start = time.perf_counter()
    grid = puzzle.solve()
    seconds = time.perf_counter() - start
    if grid:
        check(grid, cages)
    return {"grid": grid, "nodes": puzzle.nodes, "seconds": round(seconds, 3),
            "cages": [{"sum": s, "cells": cells} for s, cells in cages]}


if __name__ == "__main__":
    import os
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "puzzles", "puzzle1.json")
    result = solve_file(path)
    if not result["grid"]:
        print("Nuk ka zgjidhje.")
    else:
        for r, row in enumerate(result["grid"]):
            if r % 3 == 0:
                print("+-------+-------+-------+")
            print("| " + " | ".join(" ".join(map(str, row[i:i + 3])) for i in (0, 3, 6)) + " |")
        print("+-------+-------+-------+")
        print(f"Zgjidhja u verifikua. Nyje të kërkimit: {result['nodes']}, kohë: {result['seconds']} s")
