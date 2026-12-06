# Inteligjenca Artificiale 2026/27: detyrat semestrale

Ky repo përmban zgjidhjet e dy detyrave semestrale:

- **Detyra 1:** teknikat e painformuara të kërkimit (DFS, BFS, IDDFS, backtracking, search trees).
- **Detyra 2:** teknikat e informuara të kërkimit (A*), SAT, Constraint Programming (CSP) dhe metaheuristika.

Çdo problem është në një file të vetëm Python. Në fillim të çdo file-i (docstring) është modeli i
problemit: variablat, domain-i, kufizimet, objective function dhe landscape. Kodi nuk përdor
librari të jashtme, vetëm bibliotekën standarde të Python.

## Struktura

```
.
├── main.py                   # menuja për të gjitha problemet (opsionet 1–10)
├── common.py                 # funksione ndihmëse të përbashkëta
│
├── social_golfers.py         # Detyra 1.1  DFS + backtracking
├── sudoku.py                 # Detyra 1.2  BFS + backtracking
├── latin_square.py           # Detyra 1.3  IDDFS + backtracking
├── search_trees.py           # Detyra 1.4  search trees si SVG
├── search_trees/             #             SVG-të e gjeneruara
│
├── blocked_queens.py         # Detyra 2.1  A* me heuristika
├── guest_seating_sat.py      # Detyra 2.2  formula SAT (CNF) + DPLL
├── killer_sudoku.py          # Detyra 2.3  CSP
├── torso_decomposition.py    # Detyra 2.4  simulated annealing
├── torso_hill_climbing.py    #             hill climbing + optimumi i saktë (DP)
├── torso_nsga2.py            #             NSGA-II (evolutionary)
├── data/torso/               #             grafet e ESA-s (easy, medium, hard) + instanca e vogël
└── results/                  #             zgjidhjet e Torso-s si JSON (formati i ESA-s) dhe log-et
```

## Ekzekutimi

Duhet Python 3 (projekti është testuar me 3.14). Nuk ka varësi të jashtme.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)

python main.py                   # menuja
```

Menuja:

| Opsioni | Problemi |
|---|---|
| 1 | Social Golfers (DFS + backtracking) |
| 2 | Sudoku (BFS + backtracking) |
| 3 | Latin Square (IDDFS dhe backtracking) |
| 4 | Search trees (8-Puzzle, Missionaries and Cannibals, Rotating Workforce) si SVG |
| 5 | Blocked N-Queens (A*) |
| 6 | Ulja e mysafirëve në tavolina (SAT + DPLL) |
| 7 | Killer Sudoku (CSP) |
| 8 | Torso Decompositions (simulated annealing) |
| 9 | Torso: hill climbing në një graf të vogël, krahasuar me optimumin |
| 10 | Torso: NSGA-II |

Çdo file mund të ekzekutohet edhe vetë, me më shumë opsione (`python <file>.py --help`):

```bash
python social_golfers.py -g 8 -p 4            # 32 lojtarë; pa -w kërkon numrin maksimal të javëve
python sudoku.py hard                         # ose --puzzle me 81 karaktere
python latin_square.py 5 -m both
python search_trees.py

python blocked_queens.py -n 40 --heuristic h_adm
python guest_seating_sat.py --seed 1 --dimacs formula.cnf
python killer_sudoku.py hard
python torso_decomposition.py medium --time 600 --out results/torso_medium_sa.json
python torso_hill_climbing.py --restarts 20
python torso_nsga2.py data/torso/easy.gr --init mixed --generations 100000 --time 60
```

---

## Detyra 1: Teknikat e painformuara të kërkimit

Për çdo problem: modeli, reprezentimi (variablat, domain-i), objective function, landscape dhe
algoritmi i kërkuar.

### 1.1 Social Golfers (`social_golfers.py`)

n = g · p lojtarë luajnë një herë në javë në g grupe me p lojtarë. Për sa javë mund të luajnë pa
u takuar dy lojtarë në të njëjtin grup më shumë se një herë?

- **Reprezentimi:** `schedule[java][grupi]` = lista e lojtarëve. Variablat janë vendet (java, grupi,
  pozicioni), domain-i {0, …, n − 1}.
- **Kufizimet:** çdo lojtar luan saktësisht një herë në javë; çdo çift takohet më së shumti një herë.
- **Symmetry breaking:** lojtarët brenda grupit dhe grupet brenda javës renditen, që të mos
  provohen orarë që dallojnë vetëm në emërtim.
- **Algoritmi:** DFS me backtracking.

### 1.2 Sudoku (`sudoku.py`)

Plotësimi i një Sudoku 9×9 në tri nivele (easy, medium, hard).

- **Reprezentimi:** 81 qeliza në radhë (cell = 9 · rreshti + kolona), 0 = bosh. Variablat janë
  qelizat bosh, domain-i {1, …, 9}.
- **Kufizimet:** shifra të ndryshme në çdo rresht, kolonë dhe kuti 3×3.
- **Landscape:** 9<sup>k</sup> për k qeliza bosh, p.sh. hard: 9<sup>61</sup> ≈ 1.6 · 10<sup>58</sup>.
- **Algoritmi:** BFS me backtracking: fëmijët që shkelin një kufizim nuk gjenerohen fare.

### 1.3 Latin Square (`latin_square.py`)

Mbushja e një rrjete n × n me numrat 1..n, secili saktësisht një herë në çdo rresht dhe kolonë.

- **Reprezentimi:** n² qeliza në radhë; domain-i {1, …, n}.
- **Algoritmet:** IDDFS (thellimi iterativ i DFS) dhe backtracking, me krahasim të numrit të nyjeve.

### 1.4 Search trees (`search_trees.py`)

Ndërtimi i search tree për 8-Puzzle, Missionaries and Cannibals dhe Rotating Workforce Scheduling.
Pemët vizatohen pjesërisht (disa nivele të plota, pastaj një degë) dhe ruhen si SVG në
`search_trees/`. Gjendjet që shkelin kufizimet dhe gjendjet e përsëritura nuk zgjerohen.

---

## Detyra 2: Kërkimi i informuar, SAT, CSP dhe metaheuristika

### 2.1 Blocked N-Queens (`blocked_queens.py`): A*

N mbretëresha në një tabelë N × N me disa katrorë të bllokuar
([ASP Competition](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml)).

- **Gjendja:** tuple me kolonat e mbretëreshave, një për rresht. A* e mbush tabelën rresht pas rreshti.
- **Tri heuristika:** h1 = mbretëreshat e mbetura (admissible por nuk i dallon nyjet),
  h2 = katrorët e humbur, h3 = rreshtat e kufizuar (si MRV).
- **Heuristika admissible e propozuar, h_adm:** N − k nëse rreshtat bosh mund të lidhen me kolona të
  ndryshme (bipartite matching), përndryshe ∞. Është admissible dhe consistent, dhe i pret dead
  end-et herët: N = 20 zgjidhet me 843 nyje, N = 40 me 12 995. h1, h2 dhe h3 i kalojnë 20 000
  nyje te N = 20.

### 2.2 Ulja e mysafirëve (`guest_seating_sat.py`): SAT

100 mysafirë në 10 tavolina me nga 10 karrige, me çifte që nuk mund të ulen bashkë, çifte që duhet
të ulen bashkë, dhe dallim burra/gra më së shumti ±3 në çdo tavolinë.

- **Variablat:** x[g, t] = mysafiri g ulet në tavolinën t (1 000 variabla).
- **Formula në CNF:** çdo mysafir saktësisht në një tavolinë, më së shumti 10 për tavolinë
  (sequential counter), Apart, Together, balanca e gjinisë (≤ 6 burra dhe ≤ 6 gra) dhe
  symmetry breaking. Rreth 40 000 klauzola; mund të eksportohet në DIMACS (`--dimacs`).
- **Verifikimi:** formula zgjidhet me një DPLL të shkruar vetë (unit propagation me two watched
  literals, MRV), dhe zgjidhja kontrollohet në mënyrë të pavarur kundrejt kushteve.

### 2.3 Killer Sudoku (`killer_sudoku.py`): CSP

Sudoku pa shifra të dhëna, ku tabela ndahet në cage me shumë të dhënë
([sudoku.com/killer](https://sudoku.com/killer)).

- **CSP:** 81 variabla, domain {1, …, 9}; AllDifferent për rreshta, kolona, kuti dhe cage;
  Sum për çdo cage.
- **Inference:** forward checking, hidden single dhe generalized arc consistency për shumat, deri
  në fixpoint. **Kërkimi:** backtracking me MRV.
- **Rezultati:** easy zgjidhet vetëm me propagim (1 nyje), hard me 198 nyje. Të dy puzzle-at kanë
  zgjidhje unike.

### 2.4 Torso Decompositions (ESA SpOC 3): metaheuristika

Problemi vjen nga ESA ([SpOC 3](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)).
Zgjidhja është vektori `x = [p₁, …, pₙ, t]`: një renditje e kulmeve të grafit dhe një prag t.
Kulmet eliminohen sipas renditjes (me fill-in), dhe n − t kulmet e fundit janë **torso**. Dy
objektiva: torso sa më e madhe dhe **width** (shkalla më e madhe në torso) sa më i vogël. Dorëzohen
deri në 20 vektorë.

**Score-i i ESA-s.** Fitness i një vektori është `[width, t]`, të dyja të minimizuara. Nëse ndonjë
kulm i renditjes, edhe para t, ka shkallë mbi 500, vektori merr width 501. Score-i i përgjigjes është
**−hypervolume** i këtyre pikave me pikë referimi `[n, n]`, prandaj del negativ: **më negativ është
më mirë**. Funksionet `fitness()` dhe `score()` te `torso_decomposition.py` japin të njëjtët numra
si evaluatori zyrtar i ESA-s.

**Algoritmet:**

- `torso_decomposition.py`: renditja greedy min-degree si fillim, pastaj **simulated annealing** me
  ε-constraint (për çdo width target, maksimizo madhësinë e torsos).
- `torso_hill_climbing.py`: **hill climbing** me operatorin swap, first improvement dhe random
  restarts, në një graf të vogël (n = 16). Optimumi i saktë llogaritet me programim dinamik mbi
  2ⁿ nënbashkësi dhe shërben si upper bound.
- `torso_nsga2.py`: **NSGA-II** me OX crossover, swap mutation dhe selektim (μ + λ).

**Rezultatet** (score i ESA-s, 20 vektorë, të verifikuar me evaluatorin zyrtar):

| Grafi | ID e ESA-s | Score | Algoritmi | File |
|---|---|---|---|---|
| easy (n = 1 357) | `small-graph` | −1 819 038 | NSGA-II, 60 s | `results/torso_easy_nsga2.json` |
| medium (n = 1 399) | `medium-graph` | −1 632 411 | SA, 600 s | `results/torso_medium_sa.json` |
| hard (n = 2 426) | `large-graph` | −4 918 942 | SA, 600 s | `results/torso_hard_sa.json` |

Në instancën e vogël (n = 16), hill climbing e arrin optimumin e saktë pas 4 restart-eve. Për
grafet e ESA-s optimumi nuk dihet, sepse DP-ja do të kërkonte rreth 10⁴⁰⁸ nënbashkësi.

Çdo file JSON në `results/` është në formatin e dorëzimit të ESA-s (`decisionVector`, `problem`,
`challenge`). File-at e hill climbing dhe NSGA-II kanë edhe `method`, `score` dhe `points`
(size, width dhe fitness për çdo vektor).
