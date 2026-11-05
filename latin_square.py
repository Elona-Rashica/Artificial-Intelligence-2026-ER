"""Latin Square - Iterative Deepening Depth First Search (IDDFS) and backtracking.

Model
-----
Given n, fill an n x n grid with the numbers 1..n so that every number appears exactly
once in every row and in every column.

Representation:
    the grid as n * n cells in row-major order (cell = n * row + col).
Variables:
    the n^2 cells, filled in row-major order (one variable per level of the tree,
    so the depth of a node = number of filled cells).
Domain:
    {1, ..., n} for every cell.
Hard constraints:
    all-different in every row and every column.
Search problem:
    initial state: the empty n x n grid
    actions:       write a number into the next empty cell (row-major order)
    goal test:     all n^2 cells filled without breaking a constraint
    path cost:     not relevant, every solution is at depth n^2

Backtracking:
    DFS that fills one cell at a time and undoes it when going back; a value that
    already appears in the cell's row or column is never tried.
IDDFS:
    depth-limited DFS (with the same backtracking) for L = 0, 1, 2, ...; every solution
    is at depth n^2, so the search stops at L = n^2 (or earlier if a limit causes no
    cutoff: no solution). Both are run so their node counts can be compared.

Objective function:
    f(grid) = number of pairs of equal numbers in the same row or the same column.
    A complete grid is a solution when f(grid) = 0.

Landscape (size of the search space):
    cell by cell:                     n^(n^2)
    row by row (each row a permutation): (n!)^n
    worst-case tree nodes (b=n, d=n^2): (n^(n^2+1) - 1) / (n - 1)
"""
import argparse
import time
from math import factorial

from common import sci, tree_nodes


class LatinSquare:
    def __init__(self, n):
        self.n = n
        self.nodes = 0

    def _reset(self):
        n = self.n
        self.grid = [0] * (n * n)
        self.row_used = [0] * n  # bitmask of numbers already in each row
        self.col_used = [0] * n  # bitmask of numbers already in each column
        self.cutoff = False

    def backtracking(self):
        """Plain DFS with backtracking: the depth limit n^2 is never a real cutoff."""
        self._reset()
        self.nodes = 0
        return self.grid if self._dls(0, self.n * self.n) else None

    def iddfs(self, verbose=True):
        n = self.n
        self.nodes = 0
        for limit in range(n * n + 1):
            self._reset()
            before = self.nodes
            found = self._dls(0, limit)
            if verbose:
                print(f"  L = {limit:3}: {self.nodes - before} nodes")
            if found:
                return self.grid
            if not self.cutoff:
                return None  # the whole tree was searched without a cutoff
        return None

    def _dls(self, depth, limit):
        self.nodes += 1
        n = self.n
        if depth == n * n:
            return True
        if depth == limit:
            self.cutoff = True
            return False
        r, c = divmod(depth, n)
        for v in range(1, n + 1):
            bit = 1 << v
            # backtracking: skip values already used in this row or column
            if self.row_used[r] & bit or self.col_used[c] & bit:
                continue
            self.grid[depth] = v
            self.row_used[r] |= bit
            self.col_used[c] |= bit
            if self._dls(depth + 1, limit):
                return True
            self.grid[depth] = 0
            self.row_used[r] &= ~bit
            self.col_used[c] &= ~bit
        return False


def objective(grid, n):
    """Number of pairs of equal numbers in the same row or column."""
    conflicts = 0
    lines = [grid[r * n:(r + 1) * n] for r in range(n)] + [grid[c::n] for c in range(n)]
    for line in lines:
        for v in set(line):
            k = line.count(v)
            conflicts += k * (k - 1) // 2
    return conflicts


def report(name, solver, grid, elapsed):
    n = solver.n
    if grid is None:
        print(f"{name}: no Latin square found.")
        return
    print(f"{name}: {solver.nodes} nodes in total, {elapsed:.2f}s")
    for r in range(n):
        print(" ".join(str(v) for v in grid[r * n:(r + 1) * n]))
    print(f"Objective f = {objective(grid, n)}")


def run(n, verbose=True, method="both"):
    print(f"Latin Square n = {n}")
    print(f"Landscape: n^(n^2) = {sci(n ** (n * n))}, (n!)^n = {sci(factorial(n) ** n)}, "
          f"worst-case tree nodes (b={n}, d={n * n}): {sci(tree_nodes(n, n * n))}")
    solver = LatinSquare(n)

    if method in ("backtracking", "both"):
        t = time.time()
        grid = solver.backtracking()
        report("\nBacktracking (DFS)", solver, grid, time.time() - t)

    if method in ("iddfs", "both"):
        print()
        t = time.time()
        grid = solver.iddfs(verbose)
        report("IDDFS + backtracking", solver, grid, time.time() - t)


def main():
    parser = argparse.ArgumentParser(description="Latin square with IDDFS and backtracking")
    parser.add_argument("n", nargs="?", type=int, default=5)
    parser.add_argument("-m", "--method", choices=["iddfs", "backtracking", "both"], default="both")
    parser.add_argument("-q", "--quiet", action="store_true", help="do not print every IDDFS iteration")
    args = parser.parse_args()
    run(args.n, not args.quiet, args.method)


if __name__ == "__main__":
    main()
