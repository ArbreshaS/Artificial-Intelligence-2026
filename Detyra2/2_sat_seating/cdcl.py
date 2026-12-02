"""
Një SAT solver i thjeshtë CDCL (Conflict-Driven Clause Learning) në Python të pastër.

Teknikat: two-watched-literals, analizë e konfliktit 1-UIP, VSIDS (aktivitet i variablave
me heap), phase saving, restart sipas sekuencës Luby. Pa librari të jashtme.

Literalet janë në stilin DIMACS: +v / -v, v >= 1.
"""
from __future__ import annotations

import heapq
import time
import sys

if hasattr(sys.stdout, "reconfigure"):  # shkronjat shqipe dhe simbolet në konsolën e Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")



def luby(i):
    """Elementi i i-të (1-indeksuar) i sekuencës Luby: 1,1,2,1,1,2,4,..."""
    k = 1
    while (1 << k) - 1 < i:
        k += 1
    while True:
        if i == (1 << k) - 1:
            return 1 << (k - 1)
        i -= (1 << (k - 1)) - 1
        k = 1
        while (1 << k) - 1 < i:
            k += 1


class CDCLSolver:
    def __init__(self, num_vars, clauses):
        self.n = num_vars
        self.clauses = []          # lista e klauzolave (lista literalesh)
        self.watches = {}          # literal -> lista e indekseve të klauzolave
        self.assign = [0] * (num_vars + 1)     # 0 = e pacaktuar, 1 = true, -1 = false
        self.level = [0] * (num_vars + 1)
        self.reason = [None] * (num_vars + 1)
        self.trail = []
        self.trail_lim = []
        self.qhead = 0
        self.activity = [0.0] * (num_vars + 1)
        self.var_inc = 1.0
        self.phase = [-1] * (num_vars + 1)
        self.heap = [(-0.0, v) for v in range(1, num_vars + 1)]
        heapq.heapify(self.heap)
        self.conflicts = 0
        self.decisions = 0
        self.propagations = 0
        self.unsat = False
        for lit in range(-num_vars, num_vars + 1):
            if lit:
                self.watches[lit] = []
        for c in clauses:
            if not self._add_clause(list(dict.fromkeys(c))):
                self.unsat = True
                break

    # --- vlera e literalit: 1 true, -1 false, 0 e pacaktuar
    def value(self, lit):
        v = self.assign[abs(lit)]
        return v if lit > 0 else -v

    def _add_clause(self, c):
        if any(-l in c for l in c):
            return True  # tautologji
        if not c:
            return False
        if len(c) == 1:
            val = self.value(c[0])
            if val == -1:
                return False
            if val == 0:
                self._enqueue(c[0], None)
            return True
        idx = len(self.clauses)
        self.clauses.append(c)
        self.watches[c[0]].append(idx)
        self.watches[c[1]].append(idx)
        return True

    def _enqueue(self, lit, reason):
        v = abs(lit)
        self.assign[v] = 1 if lit > 0 else -1
        self.level[v] = len(self.trail_lim)
        self.reason[v] = reason
        self.trail.append(lit)

    def _propagate(self):
        """Kthen indeksin e klauzolës në konflikt ose None."""
        while self.qhead < len(self.trail):
            lit = self.trail[self.qhead]
            self.qhead += 1
            false_lit = -lit
            ws = self.watches[false_lit]
            i = j = 0
            while i < len(ws):
                ci = ws[i]
                i += 1
                c = self.clauses[ci]
                if c[0] == false_lit:
                    c[0], c[1] = c[1], c[0]
                if self.value(c[0]) == 1:
                    ws[j] = ci; j += 1
                    continue
                found = False
                for k in range(2, len(c)):
                    if self.value(c[k]) != -1:
                        c[1], c[k] = c[k], c[1]
                        self.watches[c[1]].append(ci)
                        found = True
                        break
                if found:
                    continue
                ws[j] = ci; j += 1
                if self.value(c[0]) == -1:
                    while i < len(ws):
                        ws[j] = ws[i]; j += 1; i += 1
                    del ws[j:]
                    return ci
                self._enqueue(c[0], ci)
                self.propagations += 1
            del ws[j:]
        return None

    def _bump(self, v):
        self.activity[v] += self.var_inc
        if self.activity[v] > 1e100:
            for u in range(1, self.n + 1):
                self.activity[u] *= 1e-100
            self.var_inc *= 1e-100
            self.heap = [(-self.activity[u], u) for u in range(1, self.n + 1) if self.assign[u] == 0]
            heapq.heapify(self.heap)
        else:
            heapq.heappush(self.heap, (-self.activity[v], v))

    def _analyze(self, confl):
        learnt = [0]
        seen = set()
        counter = 0
        p = None
        idx = len(self.trail) - 1
        cur_level = len(self.trail_lim)
        clause = self.clauses[confl]
        while True:
            for q in clause:
                if p is not None and q == p:
                    continue
                v = abs(q)
                if v not in seen and self.level[v] > 0:
                    seen.add(v)
                    self._bump(v)
                    if self.level[v] >= cur_level:
                        counter += 1
                    else:
                        learnt.append(q)
            while abs(self.trail[idx]) not in seen:
                idx -= 1
            p = self.trail[idx]
            idx -= 1
            counter -= 1
            seen.discard(abs(p))
            if counter == 0:
                break
            clause = self.clauses[self.reason[abs(p)]]
        learnt[0] = -p
        # minimizim i thjeshtë: hiq literalet, arsyeja e të cilave mbulohet nga klauzola
        lits = set(learnt)
        minimized = [learnt[0]]
        for q in learnt[1:]:
            r = self.reason[abs(q)]
            if r is None:
                minimized.append(q)
                continue
            if all(l == -q or l in lits or self.level[abs(l)] == 0 for l in self.clauses[r]):
                continue
            minimized.append(q)
        learnt = minimized
        if len(learnt) == 1:
            bt = 0
        else:
            mi = max(range(1, len(learnt)), key=lambda k: self.level[abs(learnt[k])])
            learnt[1], learnt[mi] = learnt[mi], learnt[1]
            bt = self.level[abs(learnt[1])]
        self.var_inc /= 0.95
        return learnt, bt

    def _cancel_until(self, lvl):
        if len(self.trail_lim) > lvl:
            for k in range(len(self.trail) - 1, self.trail_lim[lvl] - 1, -1):
                v = abs(self.trail[k])
                self.phase[v] = self.assign[v]
                self.assign[v] = 0
                self.reason[v] = None
                heapq.heappush(self.heap, (-self.activity[v], v))
            del self.trail[self.trail_lim[lvl]:]
            del self.trail_lim[lvl:]
            self.qhead = len(self.trail)

    def _pick(self):
        while self.heap:
            _, v = heapq.heappop(self.heap)
            if self.assign[v] == 0:
                return v if self.phase[v] > 0 else -v
        return None

    def solve(self, time_limit=None):
        """Kthen (True, modeli) / (False, None) / (None, None) nëse kalon koha."""
        t0 = time.perf_counter()
        if self.unsat or self._propagate() is not None:
            return False, None
        restart_i = 1
        budget = 100 * luby(restart_i)
        conf_since = 0
        while True:
            confl = self._propagate()
            if confl is not None:
                self.conflicts += 1
                conf_since += 1
                if not self.trail_lim:
                    return False, None
                learnt, bt = self._analyze(confl)
                self._cancel_until(bt)
                if len(learnt) == 1:
                    self._enqueue(learnt[0], None)
                else:
                    idx = len(self.clauses)
                    self.clauses.append(learnt)
                    self.watches[learnt[0]].append(idx)
                    self.watches[learnt[1]].append(idx)
                    self._enqueue(learnt[0], idx)
            else:
                if conf_since >= budget:
                    restart_i += 1
                    budget = 100 * luby(restart_i)
                    conf_since = 0
                    self._cancel_until(0)
                    if time_limit and time.perf_counter() - t0 > time_limit:
                        return None, None
                lit = self._pick()
                if lit is None:
                    return True, [v if self.assign[v] > 0 else -v for v in range(1, self.n + 1)]
                self.decisions += 1
                self.trail_lim.append(len(self.trail))
                self._enqueue(lit, None)


def read_dimacs(path):
    clauses, n = [], 0
    cur = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line[0] in "c%":
                continue
            if line[0] == "p":
                n = int(line.split()[2])
                continue
            for tok in line.split():
                x = int(tok)
                if x == 0:
                    clauses.append(cur); cur = []
                else:
                    cur.append(x)
    return n, clauses


if __name__ == "__main__":
    import sys
    n, cls = read_dimacs(sys.argv[1])
    s = CDCLSolver(n, cls)
    sat, model = s.solve()
    print("s SATISFIABLE" if sat else "s UNSATISFIABLE")
    if sat:
        print("v " + " ".join(map(str, model)) + " 0")
