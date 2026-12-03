# 4. Torso Decompositions (ESA SpOC 3) me metaheuristika

**Problemi** ([ESA Optimise](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)): jepet një graf me *n* nyje. Zgjidhja është **x = [p₁, …, pₙ, t]**, ku *p* është një permutacion i nyjeve dhe *t* një prag.

1. Nyjet eliminohen sipas permutacionit. Fqinjët e çdo nyje që vijnë më vonë në permutacion lidhen të gjithë me njëri-tjetrin (bëhen klikë).
2. **Torso** janë *n − t* nyjet e fundit. **Gjerësia** është outdegree-i maksimal brenda torsos.
3. Synimi: **torso sa më e madhe** dhe **gjerësi sa më e vogël**.

Dorëzohen deri në 20 zgjidhje, dhe cilësia e tyre matet me **hypervolume**. Grafet zyrtare (easy, medium, hard) janë në `data/`.

## Algoritmi

1. **Vlerësimi i një permutacioni.** Në vend që të shtohen të gjitha brinjët e klikës, fqinjët e mbetur të një nyje i kalohen vetëm fqinjit të saj të parë; klika krijohet kur të eliminohet ai. Bashkësitë ruhen si bit-e të një numri të plotë, prandaj një vlerësim zgjat vetëm disa milisekonda.
2. **Një permutacion jep të gjithë frontin.** Gjerësia për pragun *t* është W[t] = max(outdegree në pozicionet t…n). Pra nga një vlerësim marrim gjerësinë për çdo *t*.
3. **GRASP:** ndërtohen disa renditje me heuristikën *Min-Degree* të randomizuar. Në çdo hap eliminohet rastësisht një nyje me shkallë afër minimumit, dhe ruhet renditja më e mirë.
4. **Simulated Annealing (local search):** nga renditja më e mirë bëhen lëvizje të vogla në permutacion, si zhvendosja ose shkëmbimi i nyjeve, ose zhvendosja e nyjes me outdegree më të lartë. Përmirësimet pranohen gjithmonë. Përkeqësimet pranohen me probabilitet e^(Δ/T), dhe temperatura T ulet gradualisht.
5. Gjatë kërkimit ruhen të gjitha pikat jo-të-dominuara (madhësia, gjerësia). Në fund zgjidhen 20, duke hequr një nga një pikën që humb më pak hypervolume.

## Rezultatet

Hypervolume është i normalizuar në [0, 1], me pikë referimi (n, 501).

| Grafi | n | Ekzekutimi | Min-Degree | GRASP + SA | Gjerësia e grafit të plotë |
|---|---|---|---|---|---|
| easy | 1357 | 50 ndërtime + 6000 iteracione | 0.9604 | **0.9607** | 20 |
| medium | 1399 | 60 ndërtime + 8000 iteracione | 0.4893 | **0.5042** | 285 → **274** |
| hard | 2426 | 10 ndërtime + 400 iteracione | 0.1066 | **0.1393** | > 500 (torso e madhësisë 2252 ka gjerësi 493) |

Daljet e plota janë në `results/*.txt`. Skedarët për dorëzim në platformën e ESA-s janë `results/submission_{easy,medium,hard}.json`.

## Ekzekutimi

```bash
python torso.py easy 50 6000      # grafi, ndërtime GRASP, iteracione SA
python torso.py medium 60 8000
python torso.py hard 10 400
```
