# 2. SAT Problem: ulja e mysafirëve në tavolina

**Problemi:** 100 mysafirë duhet të ulen në 10 tavolina me nga 10 karrige, ashtu që:

- çiftet nga lista *conflicts* të mos ulen në të njëjtën tavolinë;
- çiftet nga lista *together* të ulen patjetër në të njëjtën tavolinë;
- në çdo tavolinë, dallimi mes numrit të meshkujve dhe femrave të jetë më së shumti ±3.

## Variablat

$$x_{g,t} = \text{TRUE} \iff \text{mysafiri } g \text{ ulet në tavolinën } t, \qquad g \in \{1..100\},\ t \in \{1..10\}$$

Kjo jep **1000 variabla kryesore**. Për kufizimet e kardinalitetit shtohen variabla ndihmëse $s_{i,j}$ (sequential counter).

Shënime: $G$ = bashkësia e mysafirëve, $T$ = tavolinat, $S = 10$ karrige, $D = 3$, $M \subseteq G$ meshkujt, $F \subseteq G$ femrat, $C$ = çiftet që s'mund të ulen bashkë, $B$ = çiftet që duhet të ulen bashkë.

## Formula SAT

$$\Phi = C_1 \wedge C_2 \wedge C_3 \wedge C_4 \wedge C_5 \wedge C_6$$

**C1: çdo mysafir ulet në të paktën një tavolinë**
$$\bigwedge_{g \in G} \Big( \bigvee_{t \in T} x_{g,t} \Big)$$

**C2: çdo mysafir ulet në më së shumti një tavolinë**
$$\bigwedge_{g \in G}\ \bigwedge_{t < t'} \big( \neg x_{g,t} \vee \neg x_{g,t'} \big)$$

**C3: kapaciteti, më së shumti 10 mysafirë për tavolinë**
$$\bigwedge_{t \in T} \text{AtMost}_{S}\big(x_{1,t}, \dots, x_{100,t}\big)$$
Meqë 100 = 10·10, C1 + C2 + C3 bashkë detyrojnë **saktësisht 10** mysafirë në çdo tavolinë.

**C4: mysafirët në konflikt nuk ulen bashkë**
$$\bigwedge_{(a,b) \in C}\ \bigwedge_{t \in T} \big( \neg x_{a,t} \vee \neg x_{b,t} \big)$$

**C5: mysafirët që duhet të jenë bashkë** ($x_{a,t} \leftrightarrow x_{b,t}$)
$$\bigwedge_{(a,b) \in B}\ \bigwedge_{t \in T} \big( \neg x_{a,t} \vee x_{b,t} \big) \wedge \big( x_{a,t} \vee \neg x_{b,t} \big)$$

**C6: balanca e gjinisë, |M_t − F_t| ≤ 3**

Meqë $M_t + F_t = 10$, kemi $|M_t - F_t| = |2M_t - 10| \le 3 \iff 3.5 \le M_t \le 6.5 \iff M_t \in \{4,5,6\}$.
Kjo është ekuivalente me $M_t \le 6 \wedge F_t \le 6$ (sepse $F_t \le 6 \Rightarrow M_t \ge 4$):
$$\bigwedge_{t \in T} \text{AtMost}_6\big(\{x_{g,t} : g \in M\}\big) \wedge \text{AtMost}_6\big(\{x_{g,t} : g \in F\}\big)$$
Në rastin e përgjithshëm, kufiri është $\lfloor (S + D)/2 \rfloor$.

**C7 (opsionale): thyerja e simetrisë.** Tavolinat janë identike, prandaj fiksohet $x_{1,1}$ (mysafiri i parë në tavolinën 1). Kjo nuk e ndryshon plotësueshmërinë, por e zvogëlon hapësirën e kërkimit 10 herë.

### Kodimi i AtMost-k në CNF (Sequential Counter, Sinz 2005)

Kodimi naiv i $\text{AtMost}_{10}$ mbi 100 variabla kërkon $\binom{100}{11} \approx 1.4 \cdot 10^{14}$ klauzola, gjë që është e pamundur. Me sequential counter, $s_{i,j}$ do të thotë "ndër $x_1..x_i$ ka të paktën $j$ të vërteta":

$$
\begin{aligned}
&(\neg x_1 \vee s_{1,1}), \quad (\neg s_{1,j}) \ \ (1<j\le k)\\
&\text{për } 1<i<n: \ (\neg x_i \vee s_{i,1}),\ (\neg s_{i-1,1} \vee s_{i,1}),\\
&\qquad (\neg x_i \vee \neg s_{i-1,j-1} \vee s_{i,j}),\ (\neg s_{i-1,j} \vee s_{i,j}) \ \ (1<j\le k),\\
&\qquad (\neg x_i \vee \neg s_{i-1,k})\\
&(\neg x_n \vee \neg s_{n-1,k})
\end{aligned}
$$

Kjo kërkon vetëm $O(n \cdot k)$ klauzola dhe variabla.

### Madhësia e formulës (instanca `party1.json`)

| Grupi | Klauzola |
|---|---|
| C1 të paktën një tavolinë | 100 |
| C2 më së shumti një tavolinë | 4 500 |
| C3 kapaciteti (sequential counter) | 20 690 |
| C4 konfliktet (250 çifte) | 2 500 |
| C5 bashkë (25 çifte) | 500 |
| C6 gjinia (sequential counter) | 12 620 |
| C7 simetria | 1 |
| **Gjithsej** | **40 911 klauzola, 16 780 variabla** (1000 kryesore + 15 780 ndihmëse) |

Formula në formatin standard DIMACS: `out/party1.cnf`. Mund të zgjidhet me çdo SAT solver (minisat, glucose, kissat…).

## Zgjidhësi

Formula zgjidhet me një **CDCL SAT solver** të shkruar nga zero (`cdcl.py`): two-watched literals, 1-UIP clause learning, VSIDS, phase saving dhe restarte Luby. Korrektësia e tij u testua me 300 formula të rastit 3-SAT kundrejt forcës brutale (0 gabime). Pas zgjidhjes, modeli dekodohet në ulje dhe çdo kusht **verifikohet në mënyrë të pavarur**.

## Rezultatet

| Instanca | Përshkrimi | Rezultati | Koha e zgjidhjes |
|---|---|---|---|
| `party1.json` | 250 konflikte, 25 çifte bashkë | SAT ✔ | 0.08 s |
| `party2.json` | 400 konflikte, 30 çifte bashkë | SAT ✔ | < 0.5 s |
| `party3_hard.json` | 1500 konflikte, 40 çifte bashkë | SAT ✔ | 0.38 s (104 konflikte CDCL) |
| `unsat_group11.json` | zinxhir "bashkë" me 11 persona, por tavolina ka 10 vende | UNSAT ✔ | 0.05 s |
| `unsat_61men.json` | 61 meshkuj, por maksimumi i lejuar është 10·6 = 60 | UNSAT ✔ (me numërim) | menjëherë |

Daljet e plota janë në `out/*.txt`.

**Vërejtje për mbrojtjen:** rasti `unsat_61men` është problem i tipit *pigeonhole*. Dihet që provat me rezolucion (pra edhe CDCL) për të janë eksponenciale, prandaj CDCL-ja e thjeshtë nuk e mbaron brenda 5 minutave. Për këtë arsye programi bën paraprakisht një kontroll me numërim: nëse ka më shumë se $T \cdot \lfloor (S+D)/2 \rfloor$ persona të një gjinie, formula është UNSAT.

## Përdorimi

```bash
python seating_sat.py generate --seed 7 --conflicts 300 --together 20 > instances/my.json
python seating_sat.py solve instances/party1.json --dimacs out/party1.cnf
python seating_sat.py solve instances/party1.json --solver minisat     # nëse e keni të instaluar
python cdcl.py out/party1.cnf                                          # solver-i ynë mbi DIMACS
```

Formati i instancës (JSON):

```json
{"tables": 10, "seats": 10, "max_gender_diff": 3,
 "guests": [{"id": "M1", "gender": "F"}, {"id": "M2", "gender": "M"}, ...],
 "conflicts": [["M1", "M5"], ...],
 "together":  [["M3", "M8"], ...]}
```

Gjeneratori fsheh fillimisht një ulje valide dhe pastaj nxjerr prej saj konfliktet dhe çiftet "bashkë", prandaj instancat e gjeneruara janë gjithmonë të zgjidhshme.
