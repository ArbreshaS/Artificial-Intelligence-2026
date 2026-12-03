# 2. SAT: ulja e 100 mysafirëve në 10 tavolina

**Problemi:** 100 mysafirë duhet të ulen në 10 tavolina me nga 10 karrige, sipas këtyre kushteve:

- çiftet nga lista `conflicts` nuk ulen në të njëjtën tavolinë;
- çiftet nga lista `together` ulen patjetër në të njëjtën tavolinë;
- në çdo tavolinë, dallimi mes meshkujve dhe femrave është më së shumti ±3.

Të dhënat janë në `guests.json`: gjinia e secilit mysafir, 250 çifte konflikti dhe 25 çifte "bashkë".

## Variablat

**x(g,t) = TRUE** ⇔ mysafiri *g* ulet në tavolinën *t* (g = 1..100, t = 1..10), gjithsej 1000 variabla.

## Formula

**Φ = C1 ∧ C2 ∧ C3 ∧ C4 ∧ C5 ∧ C6**

| | Kushti | Klauzolat (CNF) |
|---|---|---|
| C1 | Çdo mysafir ulet në të paktën një tavolinë | ∀g: x(g,1) ∨ x(g,2) ∨ … ∨ x(g,10) |
| C2 | Çdo mysafir ulet në më së shumti një tavolinë | ∀g, ∀t < t′: ¬x(g,t) ∨ ¬x(g,t′) |
| C3 | Çdo tavolinë ka më së shumti 10 mysafirë | ∀t: AtMost₁₀(x(1,t), …, x(100,t)) |
| C4 | Çiftet në konflikt (a,b) nuk ulen bashkë | ∀t: ¬x(a,t) ∨ ¬x(b,t) |
| C5 | Çiftet (a,b) që duhet të jenë bashkë, ulen bashkë | ∀t: (¬x(a,t) ∨ x(b,t)) ∧ (x(a,t) ∨ ¬x(b,t)) |
| C6 | Balanca e gjinisë | ∀t: AtMost₆(meshkujt në t) ∧ AtMost₆(femrat në t) |

**Shpjegimi i C3:** 100 mysafirë në 10 tavolina me ≤ 10 vende do të thotë që çdo tavolinë ka **saktësisht** 10 mysafirë.

**Shpjegimi i C6:** meqë M + F = 10, kushti |M − F| ≤ 3 jep |2M − 10| ≤ 3, pra M ∈ {4, 5, 6}. Kjo është e njëjta gjë si *M ≤ 6 dhe F ≤ 6*.

**AtMostₖ** shndërrohet në klauzola CNF me librarinë `python-sat` (`CardEnc.atmost`, kodimi *sequential counter*). Ky kodim shton disa variabla ndihmëse dhe një numër klauzolash proporcional me n·k.

## Ekzekutimi

```bash
pip install python-sat
python seating_sat.py
```

Programi:

1. ndërton formulën dhe e ruan në `seating.cnf` (formati DIMACS, që e lexon çdo SAT solver);
2. e zgjidh me solver-in Glucose;
3. e shndërron modelin në ulje dhe kontrollon që çdo kusht plotësohet.

Rezultati: **SAT**. Çdo tavolinë ka 10 mysafirë, me 4–6 meshkuj.
