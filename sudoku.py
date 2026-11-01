"""Sudoku Solver - Breadth First Search (BFS) with backtracking.

Model
-----
A 9x9 grid split into nine 3x3 boxes, some cells given. Fill the empty cells so that
every row, every column and every box contains the digits 1..9 exactly once.

Representation:
    the grid as 81 cells in row-major order (cell = 9 * row + col), 0 = empty.
Variables:
    the k empty cells, filled in row-major order (one variable per level of the tree).
Domain:
    {1, ..., 9} for every empty cell.
Hard constraints:
    all-different in each of the 9 rows, 9 columns and 9 boxes; given cells keep their value.
Backtracking:
    a child that already breaks a constraint is never generated, so dead branches
    are cut off as soon as they appear.

Search problem:
    initial state: the given puzzle
    actions:       write a digit into the first empty cell (row-major order)
    goal test:     no empty cell left and no constraint broken
    path cost:     not relevant, every solution is at depth k

Objective function:
    f(grid) = number of pairs of equal digits that share a row, column or box.
    A complete grid is a solution when f(grid) = 0.

Landscape (size of the search space):
    9^k for a puzzle with k empty cells (9^81 for the empty grid);
    worst-case BFS tree nodes: (9^(k+1) - 1) / 8.
"""
import argparse
import time
from collections import deque

from common import sci, tree_nodes

PUZZLES = {
    "easy": "003020600900305001001806400008102900700000008006708200002609500800203009005010300",
    "medium": "530070000600195000098000060800060003400803001700020006060000280000419005000080079",
    "hard": "800000000003600000070090000050007000000045700000100030001000068008500010090000400",
}

ROWS = [[9 * r + c for c in range(9)] for r in range(9)]
COLS = [[9 * r + c for r in range(9)] for c in range(9)]
BOXES = [[9 * (br + r) + bc + c for r in range(3) for c in range(3)]
         for br in (0, 3, 6) for bc in (0, 3, 6)]
UNITS = ROWS + COLS + BOXES
# PEERS[cell] = the 20 other cells in the same row, column or box
PEERS = [sorted({p for unit in UNITS if cell in unit for p in unit} - {cell}) for cell in range(81)]


def parse(text):
    digits = [0 if ch in ".0" else int(ch) for ch in text if ch in ".0123456789"]
    if len(digits) != 81:
        raise ValueError("a puzzle needs exactly 81 cells (digits, 0 or . for empty)")
    return bytes(digits)


def consistent_values(grid, cell):
    taken = {grid[p] for p in PEERS[cell]}
    return [v for v in range(1, 10) if v not in taken]


def bfs(start):
    """BFS over partial grids. Returns (solution or None, stats)."""
    frontier = deque([start])
    stats = {"expanded": 0, "generated": 1, "max_frontier": 1}
    while frontier:
        grid = frontier.popleft()
        stats["expanded"] += 1
        cell = grid.find(0)  # next variable: first empty cell in row-major order
        if cell == -1:
            return grid, stats
        for v in consistent_values(grid, cell):
            frontier.append(grid[:cell] + bytes([v]) + grid[cell + 1:])
            stats["generated"] += 1
        stats["max_frontier"] = max(stats["max_frontier"], len(frontier))
    return None, stats


def objective(grid):
    """Number of pairs of equal digits in the same row, column or box."""
    conflicts = 0
    for unit in UNITS:
        values = [grid[c] for c in unit if grid[c]]
        for v in set(values):
            k = values.count(v)
            conflicts += k * (k - 1) // 2
    return conflicts


def print_grid(grid):
    for r in range(9):
        if r and r % 3 == 0:
            print("------+-------+------")
        row = [str(grid[9 * r + c]) if grid[9 * r + c] else "." for c in range(9)]
        print(" | ".join(" ".join(row[i:i + 3]) for i in (0, 3, 6)))


def run(name, puzzle):
    start = parse(puzzle)
    k = start.count(0)
    print(f"=== {name}: {81 - k} givens, {k} empty cells ===")
    print_grid(start)
    print(f"Landscape: 9^{k} = {sci(9 ** k)} complete fillings, "
          f"worst-case BFS tree nodes (b=9, d={k}): {sci(tree_nodes(9, k))}")

    t = time.time()
    solution, stats = bfs(start)
    elapsed = time.time() - t
    print(f"BFS + backtracking: {stats['expanded']} expanded, {stats['generated']} generated, "
          f"max frontier {stats['max_frontier']}, {elapsed:.2f}s")
    if solution is None:
        print("No solution.\n")
        return
    print_grid(solution)
    givens_kept = all(s == 0 or s == x for s, x in zip(start, solution))
    print(f"Objective f = {objective(solution)}, givens kept: {givens_kept}\n")


def main():
    parser = argparse.ArgumentParser(description="Sudoku solver with BFS + backtracking")
    parser.add_argument("level", nargs="?", choices=list(PUZZLES), help="omit to run all three levels")
    parser.add_argument("--puzzle", help="your own puzzle: 81 characters, 0 or . for empty cells")
    args = parser.parse_args()
    if args.puzzle:
        run("custom", args.puzzle)
    elif args.level:
        run(args.level, PUZZLES[args.level])
    else:
        for level, puzzle in PUZZLES.items():
            run(level, puzzle)


if __name__ == "__main__":
    main()
