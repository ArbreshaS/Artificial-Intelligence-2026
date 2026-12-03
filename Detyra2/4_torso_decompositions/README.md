# 4. Torso Decompositions (ESA SpOC 3) me metaheuristika

**Problemi** ([ESA Optimise](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)): jepet një graf me *n* nyje. Zgjidhja është **x = [p₁, …, pₙ, t]**, ku *p* është një permutacion i nyjeve dhe *t* një prag.

1. Nyjet eliminohen sipas permutacionit. Fqinjët e çdo nyje që vijnë më vonë në permutacion lidhen të gjithë me njëri-tjetrin (bëhen klikë).
2. **Torso** janë *n − t* nyjet e fundit. **Gjerësia** është outdegree-i maksimal brenda torsos.
3. Synimi: **torso sa më e madhe** dhe **gjerësi sa më e vogël**.

Dorëzohen deri në 20 zgjidhje. Grafet zyrtare (easy, medium, hard) janë në `data/`.

## Rezultati (si te ESA)

Çdo zgjidhje jep pikën **(gjerësia, t)**, ku të dyja vlerat minimizohen. Çdo pikë "mbulon" drejtkëndëshin nga ajo deri te pika e referimi **(n, n)**. **Hypervolume** është sipërfaqja e bashkimit të këtyre drejtkëndëshave, dhe rezultati zyrtar është **−hypervolume**: sa më negativ, aq më mirë. Për këto grafe, rezultatet janë rreth −1 deri −2 milionë.

Nëse ndonjë hap i permutacionit ka outdegree > 500, zgjidhja nuk vlen. Këtë rregull e zbaton edhe kodi.

## Vlerësimi i një zgjidhjeje

- **Vlerësim i shpejtë:** në vend që të shtohen të gjitha brinjët e klikës, fqinjët e mbetur të një nyje i kalohen vetëm fqinjit të saj të parë; klika krijohet kur të eliminohet ai. Bashkësitë ruhen si bit-e të një numri të plotë, prandaj një vlerësim zgjat vetëm disa milisekonda.
- **Një permutacion jep të gjithë frontin:** gjerësia për pragun *t* është W[t] = max(outdegree në pozicionet t…n). Pra nga një vlerësim marrim gjerësinë për çdo *t*.
- **Funksioni objektiv:** Σₜ (n − W[t]), që është hypervolume i të gjitha pikave (W[t], t) të permutacionit. Sa më i madh, aq më mirë.

## Metaheuristikat

**Zgjidhja fillestare, GRASP:** ndërtohen disa renditje me heuristikën *Min-Degree* të randomizuar. Në çdo hap eliminohet rastësisht një nyje me shkallë afër minimumit, dhe ruhet renditja më e mirë.

**Fqinjësia:** zhvendosja ose shkëmbimi i nyjeve afër njëra-tjetrës, ose zhvendosja e një nyje me outdegree të lartë.

Të tre algoritmet e local search përdorin të njëjtën skemë: gjenerohet një fqinj, vlerësohet, dhe pranohet ose jo. Ndryshon vetëm kriteri i pranimit:

| Algoritmi | Kriteri |
|---|---|
| **Hill Climbing** | Pranohen vetëm fqinjët që nuk e përkeqësojnë zgjidhjen |
| **Simulated Annealing** | Përmirësimet pranohen gjithmonë; përkeqësimet pranohen me probabilitet e^(Δ/T), ku temperatura T ulet gradualisht nga 20 në 0.5 |
| **Iterated Local Search** | Perturbim (10 lëvizje të rastit) + Hill Climbing (200 hapa); rezultati pranohet nëse nuk është më i keq se më i miri |

**Neuroevolution:** në vend të permutacionit evoluohen peshat e një rrjeti neural të vogël, me 4 hyrje, 4 neurone tanh dhe 1 dalje.

- **Hyrjet** janë veçori të çdo nyje: shkalla e saj, si dhe shkalla mesatare, minimale dhe maksimale e fqinjëve.
- **Dalja** i jep çdo nyje një vlerë, dhe permutacioni del duke i renditur nyjet sipas saj.
- **Evolucioni:** çdo gjeneratë mban 3 rrjetet më të mira nga 12 dhe krijon të tjerat duke u shtuar peshave zhurmë Gaussiane (mutacion).

Gjatë kërkimit ruhen të gjitha pikat jo-të-dominuara (madhësia, gjerësia). Në fund zgjidhen 20, duke hequr një nga një pikën që humb më pak hypervolume.

## Rezultatet

Komanda `python torso.py compare <grafi>`: HC, SA dhe ILS nisen nga e njëjta zgjidhje GRASP; Neuroevolution nis nga zero. Të gjithë kanë të njëjtin numër vlerësimesh. Rezultati është ai zyrtar i ESA-s (−hypervolume me 20 pika); më negativ është më mirë.

| Algoritmi | easy (50 ndërtime, 4000 vlerësime) | medium (60, 4000) | hard (10, 300) |
|---|---|---|---|
| Min-Degree (pika e krahasimit) | −1,814,518 | −1,597,238 | −4,793,046 |
| GRASP | −1,814,734 | −1,609,675 | −4,793,046 |
| GRASP + Hill Climbing | **−1,814,734** | −1,609,675 | −4,830,663 |
| GRASP + Simulated Annealing | −1,814,734 | −1,609,675 | −4,832,890 |
| GRASP + Iterated Local Search | −1,814,734 | −1,609,677 | −4,817,388 |
| Neuroevolution | −1,781,293 | **−1,630,402** | **−5,330,210** |

**Përfundimi:**

- **easy:** GRASP e gjen pothuajse menjëherë zgjidhjen e mirë, dhe local search nuk e përmirëson më tej. Neuroevolution del më keq, sepse renditja sipas një rrjeti "statik" nuk e kap dot strukturën që e kap Min-Degree.
- **medium:** HC, SA dhe ILS mbeten afër GRASP-it, kurse Neuroevolution është më i miri.
- **hard:** local search e përmirëson GRASP-in (SA më së shumti), por Neuroevolution del shumë më mirë (−5.33 milionë kundrejt −4.83). Arsyeja: duke kërkuar në hapësirën e peshave të rrjetit (vetëm 20 numra), çdo mutacion ndryshon gjithë renditjen në mënyrë të koordinuar, ndërsa local search ndryshon vetëm një ose dy nyje për hap.

Daljet e plota janë në `results/*.txt`. Skedarët për dorëzim në platformën e ESA-s janë `results/submission_{easy,medium,hard}.json`; secili përmban zgjidhjen e algoritmit më të mirë për atë graf. Rezultatet e tyre janë rikontrolluar me një implementim të pavarur të vlerësimit zyrtar të ESA-s.

## Ekzekutimi

```bash
python torso.py compare easy 50 4000     # krahason të katër (ndërtime GRASP, vlerësime)
python torso.py compare medium 60 4000
python torso.py compare hard 10 300
python torso.py medium sa 20 2000        # vetëm një algoritëm: hc | sa | ils | ne
```
