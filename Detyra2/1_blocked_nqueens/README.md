# 1. Blocked N-Queens me A*

**Problemi:** N mbretëresha vendosen në një tabelë N×N, ku disa katrorë janë të bllokuar. Asnjë mbretëreshë nuk mund të jetë në katror të bllokuar dhe asnjë nuk duhet të sulmojë një tjetër (në rresht, kolonë ose diagonale). Instancat janë në formatin e garës ASP: `num(i).` dhe `block(i,j).`

## Formulimi për A*

| | |
|---|---|
| Gjendja | `cols[r]` = kolona e mbretëreshës në rreshtin r (një mbretëreshë për rresht, asnjë në katror të bllokuar) |
| Gjendja fillestare | Një kolonë e lirë e zgjedhur rastësisht për çdo rresht |
| Veprimi | Zhvendos mbretëreshën e një rreshti në një kolonë tjetër të lirë |
| Kostoja | 1 për lëvizje, pra g(n) = numri i lëvizjeve |
| Qëllimi | Asnjë konflikt |

A* zgjeron nyjen me `f(n) = g(n) + h(n)` më të vogël dhe gjen zgjidhjen me numrin më të vogël të lëvizjeve kur `h` është admissible.

## Tri heuristika (pika 2)

Për çdo vijë (kolonë, diagonale, anti-diagonale), le të jetë *k* numri i mbretëreshave në të.

- **h1, çiftet që sulmohen** = Σ k(k−1)/2
- **h2, mbretëreshat e sulmuara** = numri i mbretëreshave që kanë të paktën një sulmues
- **h3, tepricat në vija** = Σ max(0, k−1) = E_col + E_diag + E_anti

Asnjëra nga këto nuk është admissible, sepse një lëvizje e vetme mund të zgjidhë disa konflikte njëherësh.

**Shembull:** mbretëresha q ndan kolonën me një mbretëreshë, diagonalen me një tjetër dhe anti-diagonalen me një të tretë, dhe nuk ka konflikte të tjera. Atëherë h1 = 3, h2 = 4 dhe h3 = 3. Por nëse q zhvendoset në një kolonë të sigurt, të gjitha konfliktet zgjidhen me **1** lëvizje, pra h* = 1.

## Heuristika admissible (pika 3)

Nga h3 shihet se teprica ndahet në tri pjesë: E_col, E_diag dhe E_anti. Prandaj propozohet:

**h_adm = max(E_col, E_diag, E_anti)**

**Pse është admissible:** një lëvizje zhvendos vetëm **një** mbretëreshë. Ajo largohet nga saktësisht një kolonë, një diagonale dhe një anti-diagonale, kështu që secila tepricë ulet me **më së shumti 1** për lëvizje. Në qëllim, të gjitha tepricat janë 0. Prandaj duhen të paktën max(E_col, E_diag, E_anti) lëvizje, që do të thotë h_adm ≤ h*.

## Rezultatet e krahasimit

Rezultati i `python blocked_nqueens.py compare`, ku secila heuristikë niset nga e njëjta instancë dhe e njëjta gjendje fillestare:

| Instanca | Heuristika | Kosto (lëvizje) | Nyje të zgjeruara |
|---|---|---|---|
| n8 (seed 2) | h1 | 5 | 12 |
| | h2 | **6** ✗ | 20 |
| | h3 | 5 | 12 |
| | **h_adm** | **5** ✓ | 963 |
| n10 (seed 2) | h1 | 4 | 8 |
| | h2 | **6** ✗ | 12 |
| | h3 | 4 | 9 |
| | **h_adm** | **4** ✓ | 264 |
| n10 (seed 8) | h1 | **7** ✗ | 307 |
| | h2 | 6 | 106 |
| | h3 | **7** ✗ | 133 |
| | **h_adm** | **6** ✓ | 15 754 |

**Përfundimi:** h1, h2 dhe h3 e gjejnë zgjidhjen shpejt, por ndonjëherë me më shumë lëvizje se sa duhet (✗), sepse e mbivlerësojnë koston. h_adm zgjeron më shumë nyje, por gjen gjithmonë numrin minimal të lëvizjeve.

## Ekzekutimi

```bash
python blocked_nqueens.py instances/example4.lp adm    # heuristika: h1 | h2 | h3 | adm
python blocked_nqueens.py compare
```

Shembulli 4×4 nga faqja e garës zgjidhet me 2 lëvizje dhe jep `queen(1,3). queen(2,1). queen(3,4). queen(4,2).`
