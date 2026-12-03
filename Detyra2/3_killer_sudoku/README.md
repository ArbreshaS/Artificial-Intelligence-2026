# 3. Killer Sudoku me Constraint Programming

**Problemi** ([sudoku.com/killer](https://sudoku.com/killer)): rrjeta 9×9 mbushet me shifrat 1–9 sipas rregullave të Sudoku-së. Përveç kësaj, rrjeta ndahet në **kafaze**: shifrat brenda një kafazi janë të ndryshme dhe mbledhja e tyre jep shumën e shkruar në kafaz.

## Modeli CSP

| | |
|---|---|
| **Variablat** | 81 qeliza X(r,c) |
| **Domenet** | {1, …, 9} |
| **Kufizimet** | AllDifferent në çdo rresht, kolonë dhe kuti 3×3 |
| | Për çdo kafaz: AllDifferent dhe Σ qelizave = shuma e kafazit |

## Zgjidhja

- **Backtracking:** caktohet një qelizë, dhe kur dalim në rrugë pa krye kthehemi mbrapa.
- **MRV (Minimum Remaining Values):** zgjidhet qeliza me më pak vlera të mundshme.
- **Forward checking:** pas çdo caktimi:
  - vlera hiqet nga domenet e qelizave në të njëjtin rresht, kolonë, kuti dhe kafaz;
  - domenet e kafazit kufizohen në shifrat që hyjnë në ndonjë kombinim të vlefshëm. Për shembull, një kafaz me 2 qeliza dhe shumë 3 lejon vetëm {1, 2}.
  - Nëse një domen mbetet bosh, ky degë braktiset.

## Ekzekutimi

```bash
python killer_sudoku.py puzzles/puzzle1.json
python killer_sudoku.py puzzles/puzzle2.json
```

Të dyja enigmat zgjidhen për më pak se 1 sekondë, dhe zgjidhja verifikohet automatikisht (rreshta, kolona, kuti dhe shumat e kafazeve).

Për të zgjidhur një enigmë nga sudoku.com, shkruani kafazet në një skedar JSON me të njëjtin format (rreshti dhe kolona nga 1 deri në 9):

```json
{"cages": [{"sum": 15, "cells": [[1, 1], [1, 2]]}, ...]}
```
