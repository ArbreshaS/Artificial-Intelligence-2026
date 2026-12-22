# Artificial Intelligence – Semester Assignment 1

This repository contains the implementation of the first semester assignment for the Artificial Intelligence course.

The assignment focuses on uninformed search techniques, problem modeling, and search algorithms.

## Problems
1. **Social Golfers Problem** – DFS with Backtracking
2. **Sudoku Solver** – BFS with Backtracking
3. **Latin Square** – IDDFS with Backtracking
4. **Search Trees** – State-space exploration

## Technologies
- Python
- Git & GitHub

## Progress
Each problem has a separate implementation and explanation:

- [Social Golfers](Problem1_SocialGolfers/README.md)
- [Sudoku Solver](Problem2_Sudoku/README.md)
- [Latin Square](Problem3_LatinSquare/README.md)
- [Search Trees](Problem4_SearchTrees/README.md)

## Detyra 2 – Informed Search, CSP, SAT, Metaheuristics

The second assignment is in the [`Detyra2/`](Detyra2/README.md) folder:

1. **Blocked N-Queens** – A* with three heuristics and an admissible heuristic
2. **SAT** – seating 100 guests at 10 tables (CNF formula, solved with python-sat)
3. **Killer Sudoku** – Constraint Programming (backtracking + MRV + forward checking)
4. **Torso Decompositions (ESA SpOC 3)** – metaheuristics (GRASP + Hill Climbing, Simulated Annealing, Iterated Local Search; Neuroevolution)

The logic is in Python and the results are shown in a web page:

```bash
pip install -r Detyra2/requirements.txt
python Detyra2/web/server.py        # then open http://localhost:8000
```

## Detyra 3 – Game Theory: MiniMax & Alpha-Beta Pruning

The third assignment is in the [`Detyra3/`](Detyra3/README.md) folder: MiniMax and Alpha-Beta Pruning for chess on the endgame position `8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8`, for White to move and Black to move, at search depths 1–4.

```bash
pip install -r Detyra3/requirements.txt
python Detyra3/chess_minimax.py
python Detyra3/make_charts.py
```

The results are shown in a web page: run `Detyra3/start.bat`, or `python -m http.server 8001 --directory Detyra3` and open http://localhost:8001/web/.
