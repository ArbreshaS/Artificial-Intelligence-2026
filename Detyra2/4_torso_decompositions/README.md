# 4. Torso Decompositions (ESA SpOC 3) me metaheuristika

**Problemi** ([ESA Optimise](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About), [GitHub esa/SpOC3](https://github.com/esa/SpOC3)): jepet një graf i padrejtuar $G$ me $n$ nyje. Kërkohet vektori $x = [p_1, …, p_n, t]$, ku $p$ është **permutacion** i nyjeve dhe $t \in \{0..n-1\}$ është **prag**.

1. Permutacioni orienton çdo brinjë $\{u,v\}$ si $(u,v)$ nëse $u$ del para $v$.
2. Permutacioni skanohet nga e majta në të djathtë. Kur nyja $u$ ka dy fqinjë dalës $v, w$ që nuk janë të lidhur, shtohet brinja $\{v,w\}$ (fill-in).
3. **Torso** janë $n-t$ nyjet e fundit. **Gjerësia** është outdegree-i maksimal brenda torsos, duke përfshirë brinjët e shtuara.

Problemi ka **dy objektiva**: madhësia e torsos ($n-t$) duhet të jetë sa më e **madhe**, dhe gjerësia sa më e **vogël**. Dorëzohen deri në 20 vektorë, dhe fronti i tyre Pareto vlerësohet me **hypervolume**.

Grafet zyrtare janë në `data/`:

| Instanca | n | m | Dimensioni i vektorit |
|---|---|---|---|
| easy (small-graph) | 1 357 | 2 280 | 1 358 |
| medium (medium-graph) | 1 399 | 13 799 | 1 400 |
| hard (large-graph) | 2 426 | 253 895 | 2 427 |

## Ideja kryesore 1: vlerësim i shpejtë

Shtimi i drejtpërdrejtë i klikave kushton $O(\sum d^2)$. Në vend të kësaj përdoret struktura e *elimination tree* (si te faktorizimi simbolik Cholesky). Kur eliminohet $u$ me bashkësinë dalëse $O(u)$, mjafton:

$$O(v) \leftarrow O(v) \cup (O(u)\setminus\{v\}), \qquad v = \text{fqinji dalës i parë i } u \text{ në permutacion}$$

Klika krijohet në mënyrë transitive kur të eliminohet $v$. Bashkësitë ruhen si **bitset** (numra të plotë të Python-it), kështu që një vlerësim zgjat rreth **2 ms** (easy), **5 ms** (medium) dhe **50–90 ms** (hard). Korrektësia u testua kundrejt implementimit naiv me 300 grafe të rastit, si dhe me shembullin zyrtar `x=[0,1,2,4,5,3,6,8,9,7,6]` që jep madhësi 4 dhe gjerësi 2 (`test_torso.py`).

## Ideja kryesore 2: një permutacion jep të gjithë frontin

Gjerësia për pragun $t$ është $W[t] = \max_{i \ge t} deg[i]$, pra maksimumi i prapashtesës. Prandaj **një permutacion i vetëm jep kurbën e plotë** $(n-t, W[t])$ për çdo $t$. Si funksion objektiv për local search përdoret hypervolume-i i kësaj kurbe:

$$A(\pi) = \sum_{t=0}^{n-1} \big(R - \min(W_\pi[t], R)\big),\qquad R = 501$$

Kësaj i zbritet një term i vogël dytësor, $\sum deg^3$ i normalizuar në $[0,1)$. Ai thyen "pllajat" (plateaus): mes dy permutacioneve me të njëjtin profil preferohet ai me më pak nyje me shkallë të lartë. Pa këtë term, local search ngec, sepse shumica e lëvizjeve nuk e ndryshojnë maksimumin.

## Algoritmet

| Algoritmi | Përshkrimi |
|---|---|
| **Greedy** (fillestare) | Min-Degree dhe Min-Fill (heuristikat klasike të treewidth-it), renditje BFS, permutacion i rastit |
| **Hill Climbing** | Pranohet çdo fqinj që nuk është më i keq (first improvement) |
| **Simulated Annealing** | Pranon përkeqësime me probabilitet $e^{\Delta/T}$, me ftohje gjeometrike. $T_0$ kalibrohet automatikisht nga përkeqësimet mesatare. |
| **Iterated Local Search** | Perturbim (10 lëvizje të rastit) + hill climbing, me pranim "better-or-equal" |
| **GRASP** | Min-Degree i randomizuar (çelësi = deg + U(0, α)), i përsëritur shumë herë |
| **GRASP + SA** | SA që fillon nga zgjidhja më e mirë e GRASP-it (hibrid) |

**Fqinjësia (lëvizjet):** insert lokal (≤ 50 pozicione), insert i rastit, swap lokal, dhe lëvizja **bottleneck**: nyja me outdegree maksimal zhvendoset përpara ose prapa.

**Arkivi Pareto:** çdo pikë jo-e-dominuar $(t, w)$ që shihet gjatë kërkimit ruhet bashkë me permutacionin e saj. Në fund zgjidhen **≤ 20 pika që maksimizojnë hypervolume-in**, me programim dinamik (në 2D kjo zgjedhje është optimale).

## Rezultatet

Hypervolume-i llogaritet me pikë referimi $(t = n,\ w = 501)$ dhe normalizohet me $n \cdot 501$. Të gjithë algoritmet kanë të njëjtin buxhet vlerësimesh dhe të njëjtën pikë fillestare.

| Algoritmi | easy (10 000 vlerësime) | medium (8 000) | hard (600) |
|---|---|---|---|
| Min-Degree (më i miri nga 5) | 0.9604 | 0.5117 | 0.1066 |
| BFS | 0.9686 | 0.2587 | 0.1043 |
| Hill Climbing | 0.9687 | 0.5190 | **0.1252** |
| Simulated Annealing | **0.9705** | 0.5190 | 0.1228 |
| Iterated Local Search | 0.9687 | 0.5190 | 0.1210 |
| GRASP | 0.9686 | 0.5236 | 0.1025 |
| GRASP + SA | 0.9691 | **0.5406** | 0.1224 |
| **Fronti final i kombinuar (20 vektorë)** | **0.9710** | **0.5406** | **0.1253** |

Rreshtat greedy tregojnë HV-në e kurbës së plotë të një permutacioni të vetëm, kurse rreshtat e algoritmeve tregojnë HV-në e 20 pikave të zgjedhura nga arkivi.

Gjerësia e permutacionit të plotë ($t=0$) u ul nga:

- **easy:** 20 (Min-Degree) → 16 (BFS) → **15** (SA);
- **medium:** 271 (Min-Degree) → **257** (GRASP + SA);
- **hard:** 499 (Min-Degree), me përmirësime të mëdha në pjesën e frontit për torso me madhësi 400–2300.

Grafikët e fronteve dhe të konvergjencës janë në `results/plot_*.png`.

**Vërejtje:**

- Te *easy*, gjerësia e plotë është tashmë e vogël. SA e ul edhe me 1, dhe arkivi e përmirëson pjesën e trade-off-it (p.sh. torso me madhësi 99 dhe gjerësi 14).
- Te *medium*, local search nga një pikë e vetme greedy ngec në optimum lokal. Ndërtimi i randomizuar (GRASP) e diversifikon kërkimin, dhe hibridi **GRASP + SA** jep rezultatin më të mirë. Kurba e konvergjencës është ende në rritje, pra një buxhet më i madh do ta përmirësonte më tej.
- Te *hard*, vlerësimi është ~100 herë më i shtrenjtë, prandaj buxheti është i vogël. Edhe kështu, Hill Climbing e rrit HV-në me ~17% mbi Min-Degree.

## Dorëzimi në platformën e ESA-s

Skedarët `results/submission_{easy,medium,hard}.json` janë në formatin zyrtar:

```json
[{"decisionVector": [[p1,...,pn,t], ...], "problem": "medium-graph", "challenge": "spoc-3-torso-decompositions"}]
```

Çdo vektor është verifikuar në mënyrë të pavarur, si permutacion valid me $t$ në intervalin e lejuar dhe objektiva që përputhen.

> Vlerësimi zyrtar i ESA-s përdor UDP-në e tyre në pygmo, të cilën nuk e kemi në këtë repo. Vlerat e HV-së këtu janë të llogaritura nga vlerësuesi ynë sipas përshkrimit zyrtar, me pikë referimi (n, 501), prandaj shkalla e tyre mund të ndryshojë nga ajo e leaderboard-it.

## Përdorimi

```bash
python test_torso.py                                            # testet e korrektësisë
python run.py easy   --budget 10000 --grasp-iters 200
python run.py medium --budget 8000  --grasp-iters 60 --no-minfill
python run.py hard   --budget 600   --grasp-iters 12 --no-minfill   # ~5 min
```

Kërkohen Python 3.10+ (për `int.bit_count`) dhe `matplotlib` (vetëm për grafikët).
