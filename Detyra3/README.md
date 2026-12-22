# Detyra 3 – MiniMax dhe Alpha-Beta Pruning në shah

## Ekzekutimi

```bash
pip install -r Detyra3/requirements.txt
python Detyra3/chess_minimax.py    # algoritmet, thellësitë 1–4 -> results/results.json
python Detyra3/make_charts.py      # pozicioni dhe grafikët -> results/*.png
```

Për t'i parë rezultatet në faqe web, klikoni dy herë `Detyra3/start.bat`, ose ekzekutoni `python -m http.server 8001 --directory Detyra3` dhe hapni http://localhost:8001/web/.

| Skedari | Përmbajtja |
|---|---|
| `chess_minimax.py` | Evaluation Function, MiniMax, Alpha-Beta dhe matja e performancës |
| `make_charts.py` | Imazhi i pozicionit dhe grafikët e krahasimit |
| `web/index.html` | Faqja që shfaq rezultatet |
| `results/` | `results.json` dhe imazhet |

## 1. Pozicioni fillestar (Endgame)

FEN: `8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1`

![Pozicioni fillestar](results/position.png)

Pozicioni analizohet në dy skenarë:

- **White to Move**: FEN-i i mësipërm.
- **Black to Move**: i njëjti FEN me `b` në vend të `w`.

## 2. Implementimi i algoritmeve

- **MiniMax** (`minimax`): eksploron të gjitha lëvizjet deri në thellësinë e dhënë. I Bardhi zgjedh vlerën maksimale, i Ziu vlerën minimale.
- **Alpha-Beta Pruning** (`alphabeta`): i njëjti kërkim, por mban kufijtë `alpha` (më e mira e garantuar për të Bardhin) dhe `beta` (më e mira e garantuar për të Ziun). Kur `alpha >= beta`, lëvizjet e mbetura nuk eksplorohen, sepse kundërshtari nuk do ta lejonte atë linjë.

Të dy algoritmet i shqyrtojnë lëvizjet në të njëjtin rend, që krahasimi të jetë i drejtë. Mati vlerësohet me ±100000, ndërsa pati me 0.

## 3. Evaluation Function

`evaluate(board) = material + piece_position + king_safety + positional_advantage`

Vlera jepet në centipawn nga këndvështrimi i të Bardhit (100 = një ushtar). Vlera pozitive është avantazh për të Bardhin, negative për të Ziun.

| # | Elementi | Funksioni | Si llogaritet |
|---|---|---|---|
| 1 | Vlera materiale e figurave | `material` | Ushtari 100, kali 320, oficeri 330, topi 500, mbretëresha 900 |
| 2 | Pozicioni i figurave në tabelë | `piece_position` | Bonus ose penalizim për fushën ku ndodhet secila figurë (piece-square tables). Mbreti shpërblehet kur është në qendër, sepse pozicioni është endgame. |
| 3 | Siguria e mbretit | `king_safety` | +15 për çdo ushtar mbrojtës përpara mbretit dhe −10 për çdo fushë rreth mbretit të sulmuar nga kundërshtari |
| 4 | Avantazhi pozicional | `positional_advantage` | +2 për çdo fushë që kontrollojnë kali, oficeri, topi dhe mbretëresha, plus bonus për ushtarët e kaluar (passed pawns), që rritet sa më afër promovimit të jenë |

Vlerësimi i pozicionit fillestar: material 0, pozicion +25, siguria e mbretit −5, avantazh pozicional +14, gjithsej **+34 (+0.34)**. Pozicioni është pothuajse i barabartë.

## 4. Analiza e performancës dhe rezultatet e kërkuara

Evaluation Score jepet në njësi ushtari. Kohët janë matur në një ekzekutim dhe ndryshojnë pak nga një kompjuter në tjetrin. Numri i nyjeve, lëvizjet dhe PV-të janë gjithmonë të njëjta.

### White to Move

| Search Depth | Algorithm | Best Move | Nodes Explored | Execution Time (ms) | Principal Variation | Evaluation Score |
|---:|---|---|---:|---:|---|---:|
| 1 | MiniMax | Qxd5 | 9 | 1.0 | 1. Qxd5 | +9.85 |
| 1 | Alpha-Beta | Qxd5 | 9 | 0.8 | 1. Qxd5 | +9.85 |
| 2 | MiniMax | Qxd5 | 214 | 17.6 | 1. Qxd5 Kh7 | +9.75 |
| 2 | Alpha-Beta | Qxd5 | 25 | 1.6 | 1. Qxd5 Kh7 | +9.75 |
| 3 | MiniMax | Qxd5 | 4,547 | 358.5 | 1. Qxd5 f6 2. Kf3 | +10.50 |
| 3 | Alpha-Beta | Qxd5 | 306 | 22.2 | 1. Qxd5 f6 2. Kf3 | +10.50 |
| 4 | MiniMax | Qxd5 | 109,986 | 10,778.4 | 1. Qxd5 f5 2. Qe6 Kh7 | +10.09 |
| 4 | Alpha-Beta | Qxd5 | 770 | 47.8 | 1. Qxd5 f5 2. Qe6 Kh7 | +10.09 |

**Lëvizja optimale për të Bardhin është 1. Qxd5** (+10.09). Mbretëresha e zezë në d5 nuk mbrohet nga asnjë figurë, prandaj i Bardhi e merr.

### Black to Move

| Search Depth | Algorithm | Best Move | Nodes Explored | Execution Time (ms) | Principal Variation | Evaluation Score |
|---:|---|---|---:|---:|---|---:|
| 1 | MiniMax | Qxf3+ | 29 | 2.4 | 1... Qxf3+ | −9.47 |
| 1 | Alpha-Beta | Qxf3+ | 29 | 2.4 | 1... Qxf3+ | −9.47 |
| 2 | MiniMax | Qxd4 | 508 | 42.5 | 1... Qxd4 2. Qxf7+ | +0.15 |
| 2 | Alpha-Beta | Qxd4 | 199 | 17.1 | 1... Qxd4 2. Qxf7+ | +0.15 |
| 3 | MiniMax | Qxd4 | 12,720 | 1,118.8 | 1... Qxd4 2. Kg3 Qxf2+ | −2.12 |
| 3 | Alpha-Beta | Qxd4 | 3,661 | 385.4 | 1... Qxd4 2. Kg3 Qxf2+ | −2.12 |
| 4 | MiniMax | Qxd4 | 289,748 | 27,849.8 | 1... Qxd4 2. Kg1 Qa1+ 3. Qd1 | −0.72 |
| 4 | Alpha-Beta | Qxd4 | 20,416 | 1,490.7 | 1... Qxd4 2. Kg1 Qa1+ 3. Qd1 | −0.72 |

**Lëvizja optimale për të Ziun është 1... Qxd4** (−0.72). I Ziu fiton ushtarin d4.

Në thellësinë 1 zgjidhet `Qxf3+`, sepse algoritmi nuk e sheh rimarrjen `2. Kxf3`. Ky është efekti i horizontit. Në thellësinë 2, vlera +0.15 ka të njëjtin shkak: pas `2. Qxf7+`, rimarrja `Kxf7` mbetet jashtë horizontit. Nga thellësia 3 e tutje vlerësimi është i qëndrueshëm.

## 5. Krahasimi i performancës

### Tabela e krahasimit

**White to Move**

| Search Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move |
|---:|---|---:|---:|---|
| 1 | MiniMax | 9 | 1.0 | Qxd5 |
| 1 | Alpha-Beta | 9 | 0.8 | Qxd5 |
| 2 | MiniMax | 214 | 17.6 | Qxd5 |
| 2 | Alpha-Beta | 25 | 1.6 | Qxd5 |
| 3 | MiniMax | 4,547 | 358.5 | Qxd5 |
| 3 | Alpha-Beta | 306 | 22.2 | Qxd5 |
| 4 | MiniMax | 109,986 | 10,778.4 | Qxd5 |
| 4 | Alpha-Beta | 770 | 47.8 | Qxd5 |

**Black to Move**

| Search Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move |
|---:|---|---:|---:|---|
| 1 | MiniMax | 29 | 2.4 | Qxf3+ |
| 1 | Alpha-Beta | 29 | 2.4 | Qxf3+ |
| 2 | MiniMax | 508 | 42.5 | Qxd4 |
| 2 | Alpha-Beta | 199 | 17.1 | Qxd4 |
| 3 | MiniMax | 12,720 | 1,118.8 | Qxd4 |
| 3 | Alpha-Beta | 3,661 | 385.4 | Qxd4 |
| 4 | MiniMax | 289,748 | 27,849.8 | Qxd4 |
| 4 | Alpha-Beta | 20,416 | 1,490.7 | Qxd4 |

### Përmirësimi pas Alpha-Beta Pruning

| Search Depth | Skenari | Nyje më pak | Më shpejt | I njëjti Best Move, PV dhe Evaluation Score? |
|---:|---|---:|---:|---|
| 1 | White to Move | 0.0% | 1.3× | Po |
| 2 | White to Move | 88.3% | 11.0× | Po |
| 3 | White to Move | 93.3% | 16.1× | Po |
| 4 | White to Move | 99.3% | 225.5× | Po |
| 1 | Black to Move | 0.0% | 1.0× | Po |
| 2 | Black to Move | 60.8% | 2.5× | Po |
| 3 | Black to Move | 71.2% | 2.9× | Po |
| 4 | Black to Move | 93.0% | 18.7× | Po |

### Ndikimi i thellësisë së kërkimit

![Nodes Explored](results/nodes_vs_depth.png)

![Execution Time](results/time_vs_depth.png)

- **Te MiniMax** numri i nyjeve shumëfishohet me afërsisht 17–25 herë për çdo nivel thellësie, pra rritet në mënyrë eksponenciale.
- **Te Alpha-Beta** rritja është shumë më e ngadaltë. Prandaj përfitimi rritet me thellësinë: nga 0% në thellësinë 1 në 93–99% në thellësinë 4.
- **Në thellësinë 1** nuk ka prerje, sepse çdo lëvizje e lojtarit duhet vlerësuar një herë.
- **White to Move** përfiton më shumë, sepse lëvizja më e mirë (`Qxd5`) shqyrtohet e para dhe shumica e degëve të tjera priten menjëherë.
- **Koha** ndjek numrin e nyjeve pothuajse proporcionalisht.

## 6. Përfundimi

Rezultatet eksperimentale tregojnë se Alpha-Beta Pruning:

1. **Redukton numrin e nyjeve të eksploruara:** deri në 99.3% më pak (770 kundrejt 109,986 në thellësinë 4).
2. **Ruan rezultatin optimal:** në çdo test dha të njëjtin Best Move, PV dhe Evaluation Score si MiniMax.
3. **Përmirëson efikasitetin:** deri në 225 herë më shpejt në thellësinë 4.

**Lëvizjet optimale:**

- **White to Move: 1. Qxd5.** I Bardhi fiton mbretëreshën.
- **Black to Move: 1... Qxd4.** I Ziu fiton një ushtar.
