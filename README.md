# Inteligjenca Artificiale 2026/27: detyrat semestrale

Ky repo përmban zgjidhjet e tri detyrave semestrale:

- **Detyra 1:** teknikat e painformuara të kërkimit (DFS, BFS, IDDFS, backtracking, search trees).
- **Detyra 2:** teknikat e informuara të kërkimit (A*), SAT, Constraint Programming (CSP) dhe metaheuristika.
- **Detyra 3:** teoria e lojërave: MiniMax dhe Alpha-Beta pruning në një endgame shahu.

Çdo problem është në një file të vetëm Python. Në fillim të çdo file-i (docstring) është modeli i
problemit: variablat, domain-i, kufizimet, objective function dhe landscape. Kodi nuk përdor
librari të jashtme, vetëm bibliotekën standarde të Python.

## Struktura

```
.
├── main.py                   # menuja për të gjitha problemet (opsionet 1–11)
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
│
├── chess_minimax.py          # Detyra 3    MiniMax + Alpha-Beta në shah
└── results/                  #             zgjidhjet e Torso-s, rezultatet e shahut (JSON, MD, SVG) dhe log-et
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
| 11 | Shahu: MiniMax kundrejt Alpha-Beta (të dy skenarët) |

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

python chess_minimax.py --perft                # kontrolli i gjeneratorit të lëvizjeve
python chess_minimax.py --depth 6 --minimax-depth 5 --out results/chess_minimax.json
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

---

## Detyra 3: Teoria e lojërave, MiniMax dhe Alpha-Beta Pruning (`chess_minimax.py`)

Pozicioni fillestar (endgame), i analizuar me radhën e bardhë dhe me radhën e zezë:

```text
8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1

8 . . . . . . . .
7 . . . . . p k .        E bardha: Kg2, Qf3, d4, f2
6 . . . . . . p .        E zeza:   Kg7, Qd5, f7, g6
5 . . . q . . . .
4 . . . P . . . .
3 . . . . . Q . .
2 . . . . . P K .
1 . . . . . . . .
  a b c d e f g h
```

### Modeli i lojës (AIMA §5.1)

- **Gjendja:** tabela 10×12 (mailbox), radha, të drejtat e rokadës, katrori en passant.
  Lëvizjet bëhen dhe kthehen me make / unmake, pa kopjuar tabelën.
- **ACTIONS(s):** lëvizjet legale, me gjenerator të shkruar vetë (rokadë, en passant, promovim).
  Gjeneratori është kontrolluar me **perft** në 5 pozicione standarde, dhe të gjitha numrat
  përputhen me vlerat e publikuara (`python chess_minimax.py --perft`).
- **Lojtarët:** e bardha është MAX dhe e zeza MIN. Të gjitha vlerat janë nga ana e së bardhës.
- **TERMINAL / UTILITY:** mat = ±(100 000 − ply), që mati më i shpejtë të vlejë më shumë;
  pat, përsëritje e pozicionit dhe rregulli i 50 lëvizjeve = 0.
- **Cutoff (AIMA §5.4.2):** kërkimi ndalet në thellësinë d (në ply). Aty pozicioni merr vlerën e
  evaluation function.

### Evaluation function (AIMA §5.4.1)

Shuma e ponderuar e karakteristikave, në centipawns (100 = një ushtar), e bardha minus e zeza:

| # | Elementi | Si llogaritet |
|:-:|:--|:--|
| 1 | Vlera materiale | P 100, N 320, B 330, R 500, Q 900, çifti i fillimeve +30 |
| 2 | Pozicioni i figurave | piece-square tables. Tabela e mbretit përzihet mes middlegame dhe endgame sipas fazës (materiali N/B/R/Q i mbetur) |
| 3 | Siguria e mbretit | vetëm kur kundërshtari ka mbretëreshë: + ushtarët para mbretit, − katrorët rreth mbretit të sulmuar nga figurat e kundërshtarit, − afërsia e mbretëreshës kundërshtare |
| 4 | Avantazhi pozicional | mobility (katrorët ku mund të lëvizë çdo N, B, R, Q) dhe struktura e ushtarëve (passed, doubled, isolated) |

Pozicioni fillestar vlerësohet me **+0.17** (materiali është i barabartë):

| Elementi | E bardha | E zeza | W − B |
|:--|--:|--:|--:|
| material | 1100 | 1100 | +0 |
| position | 22 | −3 | +25 |
| king safety | −24 | −18 | −6 |
| mobility | 17 | 20 | −3 |
| pawns | 1 | 0 | +1 |
| **EVAL(s)** | | | **+17** |

### Algoritmet

- **MiniMax** (AIMA fig. 5.3): MAX-VALUE / MIN-VALUE mbi gjithë pemën deri në thellësinë d, O(b<sup>d</sup>).
- **Alpha-Beta** (AIMA fig. 5.7): e njëjta pemë dhe e njëjta renditje e lëvizjeve, por një degë
  pritet sapo α ≥ β. Prandaj duhet të japë saktësisht të njëjtën vlerë dhe të njëjtën lëvizje si
  MiniMax. Programi e kontrollon këtë në çdo thellësi.
- **Alpha-Beta + ordering** (AIMA §5.3.1): iterative deepening. Së pari provohet lëvizja e PV-së
  nga thellësia d − 1, pastaj kapjet (MVV-LVA), promovimet dhe killer moves. Numri i nyjeve
  përfshin të gjitha iteracionet 1..d.

Një **nyje** është një pozicion i vizituar (një thirrje e funksionit të kërkimit). **PV** është
vargu i lëvizjeve kur të dy lojtarët luajnë lëvizjet që kërkimi i gjen më të mira.

### Tabela e krahasimit (rezultate reale)

Python 3.14, një thread. Rezultatet e plota janë te `results/chess_minimax.md` dhe
`results/chess_minimax.json`, kurse log-u te `results/logs/chess.log`.

**White to move**

| Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |
|:-:|:--|--:|--:|:-:|--:|:--|
| 1 | MiniMax | 9 | 0.4 | Qxd5 | +9.65 | 1. Qxd5 |
| 1 | Alpha-Beta | 9 | 0.4 | Qxd5 | +9.65 | 1. Qxd5 |
| 2 | MiniMax | 214 | 8.7 | Qxd5 | +9.53 | 1. Qxd5 Kh7 |
| 2 | Alpha-Beta | 52 | 2.3 | Qxd5 | +9.53 | 1. Qxd5 Kh7 |
| 3 | MiniMax | 4,547 | 188.7 | Qxd5 | +10.18 | 1. Qxd5 f6 2. Kf3 |
| 3 | Alpha-Beta | 343 | 14.8 | Qxd5 | +10.18 | 1. Qxd5 f6 2. Kf3 |
| 4 | MiniMax | 109,986 | 7,079.3 | Qxd5 | +9.87 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| 4 | Alpha-Beta | 1,901 | 327.8 | Qxd5 | +9.87 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| 4 | Alpha-Beta + ordering | 793 | 76.0 | Qxd5 | +9.87 | 1. Qxd5 Kg8 2. Kf3 Kh7 |
| 5 | MiniMax | 2,372,297 | 134,980.6 | Qxd5 | +11.03 | 1. Qxd5 Kf8 2. Qf3 f5 3. Qxf5+ |
| 5 | Alpha-Beta | 14,514 | 865.7 | Qxd5 | +11.03 | 1. Qxd5 Kf8 2. Qf3 f5 3. Qxf5+ |
| 6 | Alpha-Beta | 90,702 | 4,152.0 | Qxd5 | +10.03 | 1. Qxd5 Kf8 2. Qe5 Kg8 3. Kf3 g5 |
| 6 | Alpha-Beta + ordering | 17,336 | 987.6 | Qxd5 | +10.03 | 1. Qxd5 Kf8 2. Kf3 Kg8 3. Qe5 g5 |

**Black to move**

| Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |
|:-:|:--|--:|--:|:-:|--:|:--|
| 1 | MiniMax | 29 | 1.5 | Qxf3+ | −9.56 | 1... Qxf3+ |
| 1 | Alpha-Beta | 29 | 1.7 | Qxf3+ | −9.56 | 1... Qxf3+ |
| 2 | MiniMax | 508 | 32.6 | Qg5+ | +0.29 | 1... Qg5+ 2. Kf1 |
| 2 | Alpha-Beta | 250 | 13.9 | Qg5+ | +0.29 | 1... Qg5+ 2. Kf1 |
| 3 | MiniMax | 12,720 | 602.3 | Qxd4 | −2.54 | 1... Qxd4 2. Kh2 Qxf2+ |
| 3 | Alpha-Beta | 3,258 | 145.4 | Qxd4 | −2.54 | 1... Qxd4 2. Kh2 Qxf2+ |
| 4 | MiniMax | 289,748 | 12,035.4 | Qxd4 | −0.77 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| 4 | Alpha-Beta | 12,000 | 621.9 | Qxd4 | −0.77 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| 4 | Alpha-Beta + ordering | 4,545 | 246.3 | Qxd4 | −0.77 | 1... Qxd4 2. Kg1 Qa1+ 3. Kh2 |
| 5 | MiniMax | 6,930,048 | 378,771.8 | Qxd4 | −2.48 | 1... Qxd4 2. Qc6 Qb2 3. Kf3 Qxf2+ |
| 5 | Alpha-Beta | 204,957 | 8,762.7 | Qxd4 | −2.48 | 1... Qxd4 2. Qc6 Qb2 3. Kf3 Qxf2+ |
| 6 | Alpha-Beta | 1,056,735 | 45,462.5 | Qxd4 | −0.91 | 1... Qxd4 2. Kg1 Qd2 3. Kh2 Qd6+ 4. Qf4 |
| 6 | Alpha-Beta + ordering | 107,041 | 5,452.0 | Qxd4 | −0.91 | 1... Qxd4 2. Kg1 Qd2 3. Kh2 Qd6+ 4. Qf4 |

Alpha-Beta + ordering për d = 1–3 dhe d = 5 është te `results/chess_minimax.md`. Në d = 6, MiniMax
do të kërkonte rreth 1.6 · 10<sup>8</sup> nyje (rreth 2.5 orë), prandaj nuk është ekzekutuar.

![MiniMax kundrejt Alpha-Beta](results/chess_minimax.svg)

### Analiza

**Lëvizja më e mirë.**

- **E bardha luan `Qxd5` në çdo thellësi** dhe fiton mbretëreshën (≈ +10). Mbretëresha e zezë në
  d5 nuk mbrohet nga asgjë. Mbretëresha e bardhë në f3 është e lidhur (pinned) në diagonalen
  d5–g2, prandaj e bardha ka vetëm 8 lëvizje legale.
- **E zeza luan `Qxd4` nga d = 3 deri në d = 6.** E merr ushtarin d4, e largon mbretëreshën nga
  diagonalja e sulmuar dhe e mban mbretin e bardhë nën presion. Vlera mbetet afër barazimit
  (−0.8 deri −2.5).
- Në d = 1, e zeza zgjedh `Qxf3+` me −9.56: e sheh vetëm marrjen e mbretëreshës dhe jo `Kxf3`.
  Në d = 2 e sheh rimarrjen dhe zgjedh `Qg5+`.

**Horizon effect (AIMA §5.4.2).** Për të zezën, vlera lëkundet sipas thellësisë: −2.54, −0.77,
−2.48, −0.91. Në thellësitë tek, lëvizja e fundit e PV-së është e zezës (`Qxf2+`), dhe kërkimi
ndalet para se e bardha të përgjigjet, prandaj kapja duket më e mirë se ç'është. Thellësitë çift
janë më të besueshme. Quiescence search do ta zbuste këtë. Nuk është shtuar, që MiniMax dhe
Alpha-Beta të krahasohen mbi të njëjtën pemë fikse.

**Alpha-Beta e ruan rezultatin optimal.** Në çdo thellësi dhe për të dy lojtarët, MiniMax dhe
Alpha-Beta japin **të njëjtën vlerë, të njëjtën lëvizje dhe të njëjtën PV**. Alpha-Beta pret vetëm
degë që nuk mund ta ndryshojnë vendimin.

**Reduktimi i nyjeve dhe i kohës:**

| | d | MiniMax | Alpha-Beta | Faktori | Alpha-Beta + ordering | Faktori |
|:--|:-:|--:|--:|--:|--:|--:|
| White | 4 | 109,986 | 1,901 | 58× | 793 | 139× |
| White | 5 | 2,372,297 | 14,514 | 163× | 6,962 | 341× |
| Black | 4 | 289,748 | 12,000 | 24× | 4,545 | 64× |
| Black | 5 | 6,930,048 | 204,957 | 34× | 37,289 | 186× |

Koha zvogëlohet pothuajse në të njëjtin raport. Te Black d = 5: 379 s për MiniMax, 8.8 s për
Alpha-Beta dhe 1.7 s për Alpha-Beta + ordering.

**Ndikimi i thellësisë.**

- Te MiniMax, çdo ply shtesë i shumëzon nyjet afërsisht me b ≈ 18–25 (O(b<sup>d</sup>)).
- Te Alpha-Beta pa renditje, faktori është 4–17 për ply, sepse lëvizjet provohen në radhën
  e gjenerimit.
- Me move ordering, faktori bie në 2.5–11, mesatarisht afër √b ≈ 5 të rastit më të mirë O(b<sup>d/2</sup>)
  (AIMA §5.3.1).
- Në kohën që MiniMax arrin d = 4, Alpha-Beta + ordering arrin d = 6. Kjo përputhet me AIMA-n:
  alpha-beta e zgjidh afërsisht dyfish më thellë në të njëjtën kohë.
- Fitimi rritet me thellësinë: 2–4× në d = 2, 24–163× në d = 4–5.
- Te Alpha-Beta, faktori është më i madh kur d bëhet tek (2 → 3, 4 → 5). Pema minimale e
  alpha-beta ka b<sup>⌈d/2⌉</sup> + b<sup>⌊d/2⌋</sup> − 1 gjethe (Knuth & Moore), dhe ⌈d/2⌉ rritet vetëm kur d bëhet tek.
