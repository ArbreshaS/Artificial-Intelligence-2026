# Detyra 2 – Inteligjenca Artificiale (2026)

**Tema:** Teknikat e kërkimit (A*), problemet SAT, Constraint Programming (CSP) dhe metaheuristikat (Local Search)
**Afati:** 03.12.2026

| # | Problemi | Teknika | Dosja |
|---|---|---|---|
| 1 | Blocked N-Queens | A* me 3 heuristika dhe një heuristikë admissible të provuar | [`1_blocked_nqueens/`](1_blocked_nqueens/) |
| 2 | Ulja e 100 mysafirëve në 10 tavolina | Formulë SAT (CNF, sequential counter) + CDCL solver | [`2_sat_seating/`](2_sat_seating/) |
| 3 | Killer Sudoku | CSP: backtracking + MRV + forward checking + propagim i shumave | [`3_killer_sudoku/`](3_killer_sudoku/) |
| 4 | Torso Decompositions (ESA SpOC 3) | Hill Climbing, Simulated Annealing, ILS, GRASP, hibrid | [`4_torso_decompositions/`](4_torso_decompositions/) |
| – | Rezultatet në web | Server Python + faqe HTML | [`web/`](web/), [`docs/index.html`](docs/index.html) |

Çdo dosje ka README-në e vet, me formulimin teorik, vendimet e dizajnit, rezultatet dhe udhëzimet për ekzekutim.

## Përmbledhje e rezultateve

1. **Blocked N-Queens:** heuristika e propozuar $h_{adm} = \max(E_{col}, E_{diag}, E_{anti})$ është e provuar admissible dhe konsistente. Kjo u verifikua edhe empirikisht mbi të gjitha 272 160 gjendjet e një instance 7×7, ku ka 0 mbivlerësime, ndërsa h1, h2 dhe h3 e mbivlerësojnë koston në 80–96% të gjendjeve. A* me $h_{adm}$ gjen gjithmonë numrin minimal të lëvizjeve.
2. **SAT:** formula ka 1000 variabla kryesore $x_{g,t}$ dhe 7 grupe kufizimesh. Për instancën bazë kjo jep 40 911 klauzola. Solver-i ynë CDCL i zgjidh instancat brenda < 0.5 s dhe zbulon rastet UNSAT. Formula eksportohet edhe në DIMACS.
3. **Killer Sudoku:** propagimi i kufizimeve të shumës e zvogëlon kërkimin nga ~500 000 nyje (backtracking i thjeshtë) në 6–20 nyje.
4. **Torso Decompositions:** vlerësimi me bitset zgjat rreth 2–5 ms për permutacion. Hibridi GRASP + SA jep frontin më të mirë për *medium* (gjerësia 271 → 257), dhe skedarët e dorëzimit janë gati në formatin e ESA-s.

## Rezultatet në web

Logjika është në Python; faqja web vetëm i shfaq rezultatet.

| Mënyra | Si hapet | Çfarë ofron |
|---|---|---|
| **Live** | `python web/server.py` (ose dy klikime te `start.bat` në Windows), pastaj `http://localhost:8000` | Rezultatet e eksperimenteve + zgjidhje live: instanca të reja N-Queens me A*, formula SAT të reja (me shkarkim DIMACS), redaktor Killer Sudoku për enigma nga sudoku.com, ekzekutime të metaheuristikave |
| **Statike** | hapni `docs/index.html` në shfletues (ose aktivizoni GitHub Pages nga dosja `/docs`) | Të gjitha rezultatet dhe grafikët, pa server |

```
web/server.py           serveri HTTP (vetëm libraria standarde, pa Flask)
web/api.py              API: thërret kodin Python të 4 detyrave dhe kthen JSON
web/collect_results.py  ekzekuton eksperimentet → web/results.json
web/build_static.py     ndërton docs/index.html (faqe e vetme me rezultatet e përfshira)
web/static/             HTML / CSS / JS (vetëm shfaqje: tabela, grafikë SVG, tabela shahu, Sudoku)
```

Rigjenerimi i rezultateve:

```bash
cd 4_torso_decompositions
python run.py easy --budget 10000 --grasp-iters 200
python run.py medium --budget 8000 --grasp-iters 60 --no-minfill
python run.py hard --budget 600 --grasp-iters 12 --no-minfill
cd ..
python web/collect_results.py      # ~5 min
python web/build_static.py
```

## Ekzekutimi nga terminali

```bash
# Python 3.8+ (rekomandohet 3.10+); vetëm grafikët PNG të detyrës 4 përdorin matplotlib
pip install -r requirements.txt

cd 1_blocked_nqueens      && python blocked_nqueens.py solve instances/example4.lp
cd ../2_sat_seating       && python seating_sat.py solve instances/party1.json
cd ../3_killer_sudoku     && python killer_sudoku.py solve puzzles/hard5.json
cd ../4_torso_decompositions && python test_torso.py && python run.py easy --budget 3000
```

Të gjitha algoritmet (A*, CDCL, CSP solver, metaheuristikat) janë implementuar nga zero, pa librari të jashtme optimizimi.
