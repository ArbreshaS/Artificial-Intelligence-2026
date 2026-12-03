# Detyra 2 – Inteligjenca Artificiale

**Tema:** Teknikat e informuara të kërkimit, problemet CSP dhe SAT, metaheuristikat.

| # | Problemi | Zgjidhja | Dosja |
|---|---|---|---|
| 1 | Blocked N-Queens | A* me 3 heuristika dhe një heuristikë admissible | [`1_blocked_nqueens`](1_blocked_nqueens/README.md) |
| 2 | Ulja e 100 mysafirëve | Formula SAT (CNF), e zgjidhur me python-sat | [`2_sat_seating`](2_sat_seating/README.md) |
| 3 | Killer Sudoku | Constraint Programming: backtracking + MRV + forward checking | [`3_killer_sudoku`](3_killer_sudoku/README.md) |
| 4 | Torso Decompositions | Metaheuristika: GRASP + Hill Climbing, Simulated Annealing, Iterated Local Search; Neuroevolution | [`4_torso_decompositions`](4_torso_decompositions/README.md) |

Secila dosje ka README-në e vet, me formulimin e problemit, zgjidhjen dhe rezultatet.

## Ekzekutimi

```bash
pip install -r requirements.txt     # python-sat
python web/server.py                # ose dy klikime te start.bat
```

Faqja hapet në `http://localhost:8000`. Ajo ka një seksion për secilën detyrë, me një buton që ekzekuton kodin Python dhe shfaq rezultatin. Faqja (`web/index.html`) vetëm e shfaq rezultatin; e gjithë logjika është në Python.

Secila detyrë mund të ekzekutohet edhe veçmas nga terminali, siç tregohet në README-në e saj.
