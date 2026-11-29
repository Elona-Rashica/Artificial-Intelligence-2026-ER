"""Blocked N-Queens - A* search with three heuristics and one admissible heuristic.

Model
-----
An N x N board where some squares are blocked. Place N queens on non-blocked squares so
that no two queens share a row, a column or a diagonal.
(https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml)

Representation:
    a state is the tuple of columns of the queens placed so far, one queen per row,
    rows filled from top to bottom: (c_0, c_1, ..., c_{k-1}) means queen i is at (i, c_i).
Variables:
    the N rows (one queen per row), assigned in order 0, 1, ..., N-1.
Domain:
    {0, ..., N-1} minus the blocked columns of that row.
Hard constraints:
    not on a blocked square; all columns different; all diagonals (r - c) different;
    all anti-diagonals (r + c) different.

Search problem (incremental formulation):
    initial state: the empty board ()
    actions:       put a queen in row k on a free square (not blocked, not attacked)
    goal test:     k = N queens placed
    step cost:     1 per queen, so g(n) = k and every solution has path cost N

Objective function (for a complete placement):
    f(board) = number of attacking pairs + number of queens on blocked squares.
    A placement is a solution when f = 0.

Landscape (size of the search space):
    any N squares out of the free ones:   C(F, N)  (F = N^2 - blocked)
    one queen per row:                    N^N
    one queen per row and column:         N!

A*
--
f(n) = g(n) + h(n), the frontier is a priority queue ordered by f; ties are broken in
favour of deeper nodes (larger g), so A* goes for a complete board when f is equal.
free(r) below = number of squares in row r that are neither blocked nor attacked by
the queens already placed. Children that already break a constraint are never generated.

Heuristics (k = queens placed, R = the N - k rows still empty):
    h1  remaining queens     h1 = N - k
        Exactly the cost still to pay if the board can be completed, so it never
        overestimates. But then f = g + h1 = N for every node: it gives no guidance at all
        and A* is as blind as an uninformed search (it does not notice dead ends).
    h2  lost squares         h2 = sum over r in R of (1 + (N - free(r)) / N)
        One per empty row plus the share of squares in that row that is already gone
        (blocked or attacked). Prefers boards that keep many options open. Each row adds
        between 1 and 2, so it can be up to 2(N - k): NOT admissible.
    h3  constrained rows     h3 = sum over r in R of (1 + 1 / free(r))   (infinity if free(r) = 0)
        Inspired by "minimum remaining values": a row with a single free square adds 2,
        a fully free row adds about 1. Detects dead ends (an empty row with nothing left).
        Overestimates by up to N - k: NOT admissible.

Admissible heuristic (proposed from the results of h1, h2, h3):
    What the experiments (python blocked_queens.py) show:
      - h1 is admissible but blind: f = N everywhere, A* only follows the tie-break.
      - h2 is the best of the three on small boards: it steers towards boards with many
        free squares left. But the extra "(N - free)/N" part makes f larger for deeper
        nodes, so A* keeps going back to shallow nodes and the frontier explodes for N >= 20.
      - h3 cuts dead ends (h = infinity) but its overestimation has the same effect, even
        stronger: it is the worst of the three.
    Conclusion: the overestimation hurts, the useful parts are the dead-end test (h3) and
    the "keep many squares free" preference (h2). So keep the exact value of h1 and add
    only what can be proven - a stronger dead-end test - and use h2 only to break ties:
        h_adm = N - k   if the empty rows can be matched to distinct unused columns using
                        only free squares (bipartite matching of size N - k)
              = infinity otherwise
    Admissible: if the state can be completed, the true remaining cost is exactly N - k
    (h_adm = h*); if no matching exists the state cannot be completed (true cost is
    infinity). It is even consistent (h_adm(n) <= 1 + h_adm(child)).
    Since h_adm is equal for all live nodes at the same depth, ties are broken by h2
    (fewest lost squares first); a tie-breaker does not change f, so admissibility is kept.
    Note: every solution has the same cost N, so here "optimal" only means "a solution";
    the heuristics differ in how many nodes A* has to expand to find it.
"""
import argparse
import heapq
import itertools
import random
import time
from math import comb, factorial, inf

from common import sci

EXAMPLE = """
num(1). num(2). num(3). num(4).
block(1,1). block(2,2). block(4,3).
"""


class BlockedQueens:
    def __init__(self, n, blocked):
        self.n = n
        self.blocked = set(blocked)  # 0-based (row, col)

    @classmethod
    def from_asp(cls, text):
        """Read the ASP competition format: num(1). ... block(i,j). (1-based)."""
        facts = text.replace(" ", "").replace("\n", "").split(".")
        n = sum(1 for f in facts if f.startswith("num("))
        blocked = []
        for f in facts:
            if f.startswith("block("):
                i, j = f[6:-1].split(",")
                blocked.append((int(i) - 1, int(j) - 1))
        return cls(n, blocked)

    @classmethod
    def random(cls, n, density, seed):
        rng = random.Random(seed)
        cells = [(r, c) for r in range(n) for c in range(n)]
        return cls(n, rng.sample(cells, int(density * n * n)))

    # --- board helpers -------------------------------------------------------------
    def remaining_free(self, state):
        """For every empty row (k, k+1, ..., N-1): its columns that are not blocked or attacked."""
        n, k = self.n, len(state)
        cols = set(state)
        diag = {r - c for r, c in enumerate(state)}
        anti = {r + c for r, c in enumerate(state)}
        return [[c for c in range(n) if c not in cols and r - c not in diag
                 and r + c not in anti and (r, c) not in self.blocked]
                for r in range(k, n)]

    # --- heuristics ----------------------------------------------------------------
    def h1(self, state, free):
        return self.n - len(state)

    def h2(self, state, free):
        return sum(1 + (self.n - len(cols)) / self.n for cols in free)

    def h3(self, state, free):
        if any(not cols for cols in free):
            return inf
        return sum(1 + 1 / len(cols) for cols in free)

    def h_adm(self, state, free):
        return self.n - len(state) if self.rows_matchable(free) else inf

    @staticmethod
    def rows_matchable(free):
        """Can every empty row get its own column among its free squares? (Kuhn's algorithm)"""
        owner = {}  # column -> index of the row using it

        def augment(i, seen):
            for c in free[i]:
                if c not in seen:
                    seen.add(c)
                    if c not in owner or augment(owner[c], seen):
                        owner[c] = i
                        return True
            return False

        return all(augment(i, set()) for i in range(len(free)))

    # --- A* ------------------------------------------------------------------------
    def astar(self, heuristic, max_expanded=20_000):
        """Returns (solution or None, stats). solution = tuple of columns, one per row."""
        h = getattr(self, heuristic)
        tie = self.h2 if heuristic == "h_adm" else (lambda s, f: 0)
        counter = itertools.count()
        start = ()
        free = self.remaining_free(start)
        hv = h(start, free)
        frontier = [(hv, 0, tie(start, free), next(counter), start)]
        stats = {"expanded": 0, "generated": 1, "max_frontier": 1}
        while frontier:
            f, neg_g, _, _, state = heapq.heappop(frontier)
            if f == inf:
                break  # only dead ends left
            k = len(state)
            if k == self.n:
                return state, stats
            stats["expanded"] += 1
            if stats["expanded"] > max_expanded:
                stats["limit"] = True
                return None, stats
            for c in self.remaining_free(state)[0]:
                child = state + (c,)
                free = self.remaining_free(child)
                hv = h(child, free)
                if hv == inf:
                    continue  # proven dead end: never put it in the frontier
                g = k + 1
                heapq.heappush(frontier, (g + hv, -g, tie(child, free), next(counter), child))
                stats["generated"] += 1
            stats["max_frontier"] = max(stats["max_frontier"], len(frontier))
        return None, stats

    # --- objective / output --------------------------------------------------------
    def objective(self, state):
        conflicts = sum(1 for (r1, c1), (r2, c2) in itertools.combinations(enumerate(state), 2)
                        if c1 == c2 or r1 - c1 == r2 - c2 or r1 + c1 == r2 + c2)
        return conflicts + sum(1 for r, c in enumerate(state) if (r, c) in self.blocked)

    def print_board(self, state=()):
        for r in range(self.n):
            row = []
            for c in range(self.n):
                if r < len(state) and state[r] == c:
                    row.append("Q")
                elif (r, c) in self.blocked:
                    row.append("#")
                else:
                    row.append(".")
            print(" ".join(row))

    def asp_answer(self, state):
        return " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(state))


HEURISTICS = {
    "h1": "remaining queens (admissible, blind)",
    "h2": "lost squares",
    "h3": "constrained rows (1 + 1/free)",
    "h_adm": "matching dead-end test (admissible)",
}


def run(problem, name, heuristics=tuple(HEURISTICS), max_expanded=20_000, show_board=True):
    n = problem.n
    free_cells = n * n - len(problem.blocked)
    print(f"=== {name}: N = {n}, {len(problem.blocked)} blocked squares ===")
    if show_board:
        problem.print_board()
    print(f"Landscape: C({free_cells}, {n}) = {sci(comb(free_cells, n))}, "
          f"N^N = {sci(n ** n)}, N! = {sci(factorial(n))}")
    print(f"{'heuristic':<44}{'expanded':>10}{'generated':>11}{'time':>9}  result")
    best = None
    for hname in heuristics:
        t = time.time()
        solution, stats = problem.astar(hname, max_expanded)
        elapsed = time.time() - t
        if solution is not None:
            result = f"solved, f = {problem.objective(solution)}"
            best = best or solution
        elif stats.get("limit"):
            result = f"stopped after {max_expanded} expansions"
        else:
            result = "no solution"
        label = f"{hname}: {HEURISTICS[hname]}"
        print(f"{label:<44}{stats['expanded']:>10}{stats['generated']:>11}{elapsed:>8.2f}s  {result}")
    if best is not None:
        print("Solution:", problem.asp_answer(best))
        if show_board:
            problem.print_board(best)
    print()


def main():
    parser = argparse.ArgumentParser(description="Blocked N-Queens with A*")
    parser.add_argument("--file", help="instance in the ASP competition format (num/block facts)")
    parser.add_argument("-n", type=int, help="random instance of size n (instead of the examples)")
    parser.add_argument("--density", type=float, default=0.15, help="share of blocked squares")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--heuristic", choices=list(HEURISTICS), help="run only this heuristic")
    parser.add_argument("--max-expanded", type=int, default=20_000)
    args = parser.parse_args()
    hs = (args.heuristic,) if args.heuristic else tuple(HEURISTICS)

    if args.file:
        with open(args.file) as f:
            run(BlockedQueens.from_asp(f.read()), args.file, hs, args.max_expanded)
    elif args.n:
        problem = BlockedQueens.random(args.n, args.density, args.seed)
        run(problem, f"random (seed {args.seed})", hs, args.max_expanded, args.n <= 30)
    else:
        run(BlockedQueens.from_asp(EXAMPLE), "example from the benchmark page", hs, args.max_expanded)
        for n in (8, 12, 16, 20):
            problem = BlockedQueens.random(n, 0.15, seed=n)
            run(problem, f"random (seed {n})", hs, args.max_expanded, n <= 12)


if __name__ == "__main__":
    main()
