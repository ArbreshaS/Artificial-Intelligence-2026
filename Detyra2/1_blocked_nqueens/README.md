# 1. Blocked N-Queens Problem me A*

**Problemi** ([ASP Competition](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml)): vendosen N mbretëresha në tabelë N×N ku disa katrorë janë të bllokuar, ashtu që asnjë mbretëreshë të mos jetë në katror të bllokuar dhe asnjë çift të mos sulmohet (rresht, kolonë, diagonale).

Hyrja është në formatin e garës (`num(1). … num(N).` dhe `block(i,j).`), kurse dalja në formatin `queen(i,j).`.

## Formulimi si problem kërkimi për A*

| Elementi | Përkufizimi |
|---|---|
| Gjendja | `cols = (c₁,…,c_N)`: mbretëresha e rreshtit *r* është në kolonën *c_r*. Çdo rresht ka saktësisht një mbretëreshë (kjo vlen për çdo zgjidhje valide), dhe asnjë nuk vendoset në katror të bllokuar. |
| Gjendja fillestare | Për çdo rresht zgjidhet rastësisht (me seed) një kolonë e lirë. |
| Veprimet | Zhvendos mbretëreshën e rreshtit *r* në një kolonë tjetër të lirë. |
| Kostoja e hapit | 1, pra *g(n)* = numri i lëvizjeve. |
| Testi i qëllimit | Asnjë konflikt në kolona, diagonale (*r−c*) ose anti-diagonale (*r+c*). |

A* përdor `f(n) = g(n) + h(n)`, një priority queue (heap) dhe një closed set. Me heuristikë admissible, A* gjen **numrin minimal të lëvizjeve** nga gjendja fillestare deri te një zgjidhje.

> **Pse ky formulim?** Në formulimin klasik "vendos mbretëreshat një nga një", çdo zgjidhje ka saktësisht koston N, prandaj `f = N` për çdo nyje dhe A* degjeneron në kërkim pa informacion. Në formulimin me gjendje të plotë, heuristikat ndikojnë realisht dhe dallimi admissible / jo-admissible duket qartë në rezultate.

## Pika 2: tri heuristika

Për çdo vijë (kolonë, diagonale, anti-diagonale), le të jetë `cnt` numri i mbretëreshave në të:

| | Heuristika | Formula | Intuita |
|---|---|---|---|
| **h1** | Çiftet që sulmohen | Σ C(cnt, 2) | Sa çifte konfliktesh ka. |
| **h2** | Mbretëreshat e sulmuara | #{q : q ka të paktën një sulmues} | Sa mbretëresha duhet "rregulluar". |
| **h3** | Tepricat në vija | Σ max(0, cnt−1) = E_col + E_diag + E_anti | Sa mbretëresha janë "të tepërta" në vijat e tyre. |

## Pika 3: heuristika admissible e propozuar

$$h_{adm}(n) = \max(E_{col},\ E_{diag},\ E_{anti})$$

**Prova e admissibility:** një lëvizje zhvendos vetëm **një** mbretëreshë. Ajo del nga saktësisht një kolonë, një diagonale dhe një anti-diagonale, kështu që secila nga E_col, E_diag, E_anti mund të ulet **më së shumti me 1** për lëvizje. Në gjendjen qëllim të treja janë 0, pra duhen të paktën `max(E_col, E_diag, E_anti)` lëvizje. Rrjedhimisht `h_adm(n) ≤ h*(n)`.

**Konsistenca:** për çdo lëvizje *n → n'*, `|h_adm(n) − h_adm(n')| ≤ 1 = c(n,n')`, pra heuristika është edhe monotone. Kjo do të thotë që A* nuk ka nevojë t'i rihapë nyjet.

**Si lidhet me pikën 2:** h3 e mbivlerëson koston, sepse një lëvizje mund të heqë deri në 3 teprica njëherësh. Kjo të çon te kufiri `⌈h3/3⌉`, i cili është admissible. Por `max(E_col, E_diag, E_anti) ≥ ⌈(E_col+E_diag+E_anti)/3⌉` gjithmonë (maksimumi ≥ mesatarja), prandaj **h_adm e dominon ⌈h3/3⌉**. h1 dhe h2 nuk mund të "riparohen" lehtë, sepse një lëvizje mund të zgjidhë O(N) çifte ose mbretëresha njëherësh.

## Rezultatet

### Kontrolli empirik i admissibility

`h*` u llogarit saktësisht me BFS të kundërt nga të gjitha gjendjet qëllim, mbi **të gjithë** hapësirën e gjendjeve (`python blocked_nqueens.py verify --n 7 --seed 3`):

| Heuristika (N=7, 272 160 gjendje) | Gjendje ku h > h* | Mbivlerësimi max | Mesatarja h/h* |
|---|---|---|---|
| h1: çiftet që sulmohen | 87.95% | 15 | 1.697 |
| h2: mbretëresha të sulmuara | 96.05% | 5 | 1.600 |
| h3: teprica në vija | 80.27% | 7 | 1.409 |
| ⌈h3/3⌉ | **0%** | 0 | 0.553 |
| **h_adm = max(E)** | **0%** | 0 | **0.684** |

Pra h1, h2 dhe h3 **nuk** janë admissible. h_adm nuk e mbivlerëson asnjëherë koston dhe është më informative (më afër h*) se ⌈h3/3⌉. Rezultatet për N=6 janë në `results/verify_n6.txt`.

### Krahasimi i A* me heuristika të ndryshme

`python blocked_nqueens.py experiment --sizes 6 8 10 12 --seeds 1 2 3 --max-expansions 50000`. Instancat kanë 15% katrorë të bllokuar dhe kufi prej 50 000 nyjesh të zgjeruara. Tabela e plotë është në `results/experiment.txt`.

| Heuristika | Të zgjidhura (nga 12) | Kosto totale (lëvizje) | Nyje të zgjeruara | Koha |
|---|---|---|---|---|
| h1 | 12 | 86 | 1 128 | 0.59 s |
| h2 | 12 | 83 | 1 337 | 0.60 s |
| h3 | 12 | 82 | 867 | 0.50 s |
| ⌈h3/3⌉ (admissible) | 9 | 47* | 31 215 | 14.7 s |
| **h_adm (admissible)** | 11 | **61*** | 47 927 | 28.9 s |

\* Kostot totale nuk krahasohen direkt, sepse heuristikat admissible zgjidhën më pak instanca brenda kufirit. Krahasimi i drejtë bëhet për çdo instancë veç e veç (në `results/experiment.txt`). Aty, kur h_adm e gjen zgjidhjen, kostoja e saj është gjithmonë ≤ e çdo heuristike tjetër. Për shembull, N=6 seed 3 jep 5 lëvizje kundrejt 6, dhe N=8 seed 3 jep 5 kundrejt 7–8.

**Përfundimi:** heuristikat jo-admissible (h1–h3) janë shumë më të shpejta, por nuk garantojnë rrugën optimale. h_adm garanton optimalitetin, me kosto më shumë nyje të zgjeruara, dhe zgjeron më pak nyje se kufiri tjetër admissible ⌈h3/3⌉ (dominanca).

## Përdorimi

```bash
python blocked_nqueens.py solve instances/example4.lp                 # shembulli nga faqja e garës
python blocked_nqueens.py solve instances/n8.lp --heuristic excess    # pairs | attacked | excess | excess3 | adm
python blocked_nqueens.py solve instances/n12.lp --heuristic adm --weight 2   # Weighted A*
python blocked_nqueens.py generate --n 10 --density 0.2 --seed 5 > instances/n10b.lp
python blocked_nqueens.py experiment
python blocked_nqueens.py verify --n 6
```

Shembull i daljes për instancën 4×4 të faqes së garës:

```
Zgjidhja (kosto=2, zgjeruar=3, ...):
# . Q .
Q # . .
. . . Q
. Q # .
queen(1,3). queen(2,1). queen(3,4). queen(4,2).
```

Kërkohet vetëm Python 3.8+, pa librari të jashtme.
