# 3. Killer Sudoku me Constraint Programming (CSP)

**Problemi** ([sudoku.com/killer](https://sudoku.com/killer)): rrjeta 9×9 mbushet me shifrat 1–9 sipas rregullave të Sudoku-së. Përveç kësaj, rrjeta ndahet në **kafaze** (cages) dhe secili kafaz ka një shumë të dhënë. Shifrat brenda një kafazi duhet të jenë të ndryshme dhe të japin shumën e kafazit. Ndryshe nga Sudoku klasik, nuk jepet asnjë shifër fillestare.

## Modeli CSP ⟨X, D, C⟩

| | |
|---|---|
| **Variablat X** | $X_{r,c}$ për $r,c \in \{1..9\}$, gjithsej 81 variabla |
| **Domenet D** | $D(X_{r,c}) = \{1,…,9\}$ |
| **Kufizimet C** | 1. `AllDifferent` për secilin nga 9 rreshtat |
| | 2. `AllDifferent` për secilën nga 9 kolonat |
| | 3. `AllDifferent` për secilën nga 9 kutitë 3×3 |
| | 4. Për çdo kafaz $K$ me shumë $s_K$: `AllDifferent(K)` dhe $\sum_{(r,c)\in K} X_{r,c} = s_K$ |

## Zgjidhësi

Zgjidhësi është shkruar nga zero në Python, pa librari CP.

- **Backtracking search**, me:
  - **MRV** (Minimum Remaining Values) për zgjedhjen e variablës, dhe **degree heuristic** për barazimet;
  - **LCV** (Least Constraining Value), opsionale, për renditjen e vlerave.
- **Forward checking:** pas çdo caktimi, vlera hiqet nga domenet e "fqinjëve" (qelizat në të njëjtin rresht, kolonë, kuti ose kafaz).
- **Propagim i kufizimeve deri në pikë fikse**, në mënyrën `full`:
  - *naked singles:* domeni me një vlerë e heq atë vlerë nga fqinjët;
  - *hidden singles:* nëse një shifër mund të shkojë vetëm në një qelizë të një njësie, ajo caktohet aty;
  - *kufizimi i shumës (GAC):* për çdo kafaz me *k* qeliza dhe shumë *s*, llogariten paraprakisht të gjitha kombinimet $\{d_1 < … < d_k\}$ me $\sum d_i = s$. Kombinimet që nuk përputhen më me domenet aktuale hidhen poshtë; kontrolli bëhet me *bipartite matching* qelizë→shifër. Domeni i çdo qelize kufizohet në unionin e kombinimeve që mbeten. Për shembull, kafazi me 2 qeliza dhe shumë 3 detyron {1,2}, kurse ai me shumë 17 detyron {8,9}.
- Domenet ruhen si **bitmask**, për shpejtësi.
- Kërkimi vazhdon deri te zgjidhja e dytë, që të **verifikohet uniciteti**.

## Rezultatet

`python killer_sudoku.py compare puzzles/*.json` krahason katër nivele propagimi mbi 5 enigma (rezultatet e plota janë në `results/compare.txt`):

| Enigma | bt (backtracking i thjeshtë) | fc (MRV + forward checking) | **full (propagim i plotë)** | full + LCV |
|---|---|---|---|---|
| gen1 | 491 698 nyje / 5.5 s | 29 231 / 9.6 s | **16 / 0.04 s** | 9 / 0.03 s |
| gen2 | 368 462 / 4.7 s | 42 113 / 11.9 s | **19 / 0.04 s** | 23 / 0.06 s |
| gen3 | 863 815 / 8.8 s | 12 654 / 4.0 s | **16 / 0.04 s** | 36 / 0.11 s |
| hard4 | 108 868 / 1.4 s | 2 686 / 0.6 s | **10 / 0.03 s** | 20 / 0.06 s |
| hard5 | > 5 milion, **time-out 60 s** | 106 537 / 27 s | **6 / 0.03 s** | 6 / 0.03 s |

**Përfundimi:** propagimi i kufizimit të shumës ("cilat kombinime shifrash janë të mundshme në këtë kafaz") e zvogëlon pemën e kërkimit me 4–5 rende madhësie. Me propagim të plotë, enigmat zgjidhen me vetëm 6–20 nyje. Kjo është ideja qendrore e Constraint Programming: **inference > search**. LCV nuk sjell përfitim të qëndrueshëm këtu, sepse propagimi i fortë e bën renditjen e vlerave pothuajse të parëndësishme.

Shembull i daljes (`python killer_sudoku.py solve puzzles/gen1.json`):

```
l n j j j C h h h
l n o o t c c g g
...
Shumat: a=26, b=20, c=14, ...

+-------+-------+-------+
| 5 1 4 | 8 6 7 | 3 9 2 |
| 9 3 2 | 1 5 4 | 8 6 7 |
| 6 8 7 | 3 9 2 | 1 5 4 |
+-------+-------+-------+
...
Zgjidhja u verifikua, është unike. Nyje=19, backtracks=44, kohë=0.059s
```

## Si të futni një enigmë nga sudoku.com

Formati më i lehtë është **grid**. Shkruani 9 rreshta ku çdo shkronjë shënon kafazin (shih `puzzles/example_grid_format.json`):

```json
{"grid": ["l n j j j C h h h", "l n o o t c c g g", "..."],
 "sums": {"a": 26, "b": 20, "...": 0}}
```

Ose përdorni formatin me koordinata: `{"cages": [{"sum": 15, "cells": [[1,1],[1,2]]}, ...]}`, me rreshtin dhe kolonën nga 1 deri në 9.

Programi kontrollon që kafazet të mbulojnë të 81 qelizat dhe që shuma totale të jetë 405 (= 9·45).

## Përdorimi

```bash
python killer_sudoku.py solve puzzles/hard5.json                # mënyra 'full' si parazgjedhje
python killer_sudoku.py solve puzzles/hard5.json --mode fc      # bt | fc | full
python killer_sudoku.py compare puzzles/*.json
python killer_sudoku.py generate --seed 9 --hard > puzzles/new.json
```

Enigmat në `puzzles/` janë gjeneruar nga programi. Gjeneratori krijon një rrjetë të rastit, e ndan në kafaze dhe i ndan kafazet derisa zgjidhja të jetë **unike**, gjë që verifikohet me vetë solver-in. Kërkohet vetëm Python 3.8+.
