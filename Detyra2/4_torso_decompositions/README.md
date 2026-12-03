# 4. Torso Decompositions (ESA SpOC 3) me metaheuristika

**Problemi** ([ESA Optimise](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)): jepet një graf me *n* nyje. Zgjidhja është **x = [p₁, …, pₙ, t]**, ku *p* është një permutacion i nyjeve dhe *t* një prag.

1. Nyjet eliminohen sipas permutacionit. Fqinjët e çdo nyje që vijnë më vonë në permutacion lidhen të gjithë me njëri-tjetrin (bëhen klikë).
2. **Torso** janë *n − t* nyjet e fundit. **Gjerësia** është outdegree-i maksimal brenda torsos.
3. Synimi: **torso sa më e madhe** dhe **gjerësi sa më e vogël**.

Dorëzohen deri në 20 zgjidhje, dhe cilësia e tyre matet me **hypervolume**. Grafet zyrtare (easy, medium, hard) janë në `data/`.

## Vlerësimi i një zgjidhjeje

- **Vlerësim i shpejtë:** në vend që të shtohen të gjitha brinjët e klikës, fqinjët e mbetur të një nyje i kalohen vetëm fqinjit të saj të parë; klika krijohet kur të eliminohet ai. Bashkësitë ruhen si bit-e të një numri të plotë, prandaj një vlerësim zgjat vetëm disa milisekonda.
- **Një permutacion jep të gjithë frontin:** gjerësia për pragun *t* është W[t] = max(outdegree në pozicionet t…n). Pra nga një vlerësim marrim gjerësinë për çdo *t*.
- **Funksioni objektiv:** sipërfaqja Σₜ (501 − W[t]), që është hypervolume i kurbës së permutacionit. Sa më e madhe, aq më mirë.

## Metaheuristikat

**Zgjidhja fillestare, GRASP:** ndërtohen disa renditje me heuristikën *Min-Degree* të randomizuar. Në çdo hap eliminohet rastësisht një nyje me shkallë afër minimumit, dhe ruhet renditja më e mirë.

**Fqinjësia:** zhvendosja ose shkëmbimi i nyjeve afër njëra-tjetrës, ose zhvendosja e një nyje me outdegree të lartë.

Të tre algoritmet e local search përdorin të njëjtën skemë: gjenerohet një fqinj, vlerësohet, dhe pranohet ose jo. Ndryshon vetëm kriteri i pranimit:

| Algoritmi | Kriteri |
|---|---|
| **Hill Climbing** | Pranohen vetëm fqinjët që nuk e përkeqësojnë zgjidhjen |
| **Simulated Annealing** | Përmirësimet pranohen gjithmonë; përkeqësimet pranohen me probabilitet e^(Δ/T), ku temperatura T ulet gradualisht nga 20 në 0.5 |
| **Iterated Local Search** | Perturbim (10 lëvizje të rastit) + Hill Climbing (200 hapa); rezultati pranohet nëse nuk është më i keq se më i miri |

Gjatë kërkimit ruhen të gjitha pikat jo-të-dominuara (madhësia, gjerësia). Në fund zgjidhen 20, duke hequr një nga një pikën që humb më pak hypervolume.

## Rezultatet

Komanda `python torso.py compare <grafi>`: secili algoritëm niset nga e njëjta zgjidhje GRASP dhe ka të njëjtin numër iteracionesh. Hypervolume llogaritet me 20 pika dhe është i normalizuar në [0, 1], me pikë referimi (n, 501).

| Algoritmi | easy (50 ndërtime, 4000 iteracione) | medium (60, 4000) | hard (10, 300) |
|---|---|---|---|
| Min-Degree (pika e krahasimit) | 0.9604 | 0.4864 | 0.1012 |
| GRASP | 0.9607 | 0.5042 | 0.1012 |
| GRASP + Hill Climbing | 0.9607 | 0.5042 | **0.1324** |
| GRASP + Simulated Annealing | 0.9607 | **0.5042** | 0.1283 |
| GRASP + Iterated Local Search | 0.9607 | 0.5042 | 0.1214 |

**Përfundimi:**

- **easy:** grafi është i lehtë dhe GRASP e gjen pothuajse menjëherë zgjidhjen e mirë (gjerësia e grafit të plotë 20). Local search nuk gjen përmirësim të dukshëm.
- **medium:** përmirësimi kryesor vjen nga GRASP (0.4864 → 0.5042). Të tre algoritmet e local search ndryshojnë vetëm pas decimalit të katërt; SA del pak më mirë.
- **hard:** këtu local search ka efektin më të madh. Hill Climbing e rrit hypervolume-in me ~31% (0.1012 → 0.1324), SA me ~27%, ILS me ~20%. Me pak iteracione, Hill Climbing ia del më mirë, sepse SA "harxhon" një pjesë të iteracioneve duke pranuar përkeqësime, kurse ILS i ndan ato në disa rifillime.

Daljet e plota janë në `results/*.txt`. Skedarët për dorëzim në platformën e ESA-s janë `results/submission_{easy,medium,hard}.json`; secili përmban zgjidhjen e algoritmit më të mirë për atë graf.

## Ekzekutimi

```bash
python torso.py compare easy 50 4000     # krahason HC, SA, ILS (ndërtime GRASP, iteracione)
python torso.py compare medium 60 4000
python torso.py compare hard 10 300
python torso.py medium sa 20 2000        # vetëm një algoritëm: hc | sa | ils
```
