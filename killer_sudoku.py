"""Killer Sudoku - Constraint Programming (CSP): backtracking + MRV + constraint propagation.

Model
-----
A 9x9 Sudoku without given digits. Instead the grid is split into cages (groups of
neighbouring cells), each with a sum. Fill the grid so that it is a valid Sudoku, the
digits of every cage add up to its sum and no digit repeats inside a cage.
(https://sudoku.com/killer)

CSP (X, D, C)  - AIMA chapter 6:
    X  variables:  the 81 cells, cell = 9 * row + col
    D  domains:    {1, ..., 9} for every cell
    C  constraints:
        AllDifferent(row)  for the 9 rows
        AllDifferent(col)  for the 9 columns
        AllDifferent(box)  for the 9 3x3 boxes
        AllDifferent(cage) and Sum(cage) = s  for every cage

Constraint propagation (run at the start and after every assignment):
    - AllDifferent: a value given to a cell is removed from the domains of its peers
      (forward checking); a value that fits only one cell of a unit is given to it
      (hidden single).
    - Cage sum (generalized arc consistency): for a cage with cells c1..ck and sum s,
      value v stays in D(ci) only if there is a combination of k distinct digits with
      sum s that contains v and fits the domains of the other cells.
    Propagation is repeated until nothing changes (fixpoint), like AC-3. An empty domain
    means the current partial assignment cannot be completed -> backtrack.

Search: backtracking search (AIMA fig. 6.5)
    variable ordering:  MRV - the cell with the smallest domain
    value ordering:     the domain in increasing order
    inference:          the propagation above (MAC-style: maintain consistency)

Objective function (for a complete grid):
    f(grid) = number of pairs of equal digits in a row / column / box / cage
              + number of cages whose sum is wrong.
    A grid is a solution when f = 0.

Landscape (size of the search space):
    9^81 ~ 1.97e77 assignments of the 81 cells;
    about 6.67e21 valid Sudoku grids, the cages pick one of them.
"""
import argparse
import time
from itertools import combinations

from common import sci

# A puzzle is a 9x9 map of cage letters plus the sum of every cage. Both puzzles have a
# unique solution (checked with solve(count_limit=2)); bigger cages make it harder.
PUZZLES = {
    "easy": ("""
        aabccdeee
        fghhiijjj
        fghkkllmn
        fookpqqrn
        stuvpprrw
        ttuvxxyyy
        zABBCDDEF
        GAHHCIDJF
        GKKKLIMJF
        """, {"a": 8, "b": 4, "c": 13, "d": 8, "e": 12, "f": 15, "g": 16, "h": 11,
              "i": 14, "j": 15, "k": 14, "l": 7, "m": 6, "n": 10, "o": 14, "p": 14,
              "q": 5, "r": 18, "s": 4, "t": 10, "u": 9, "v": 17, "w": 1, "x": 6,
              "y": 19, "z": 9, "A": 14, "B": 6, "C": 4, "D": 15, "E": 8, "F": 18,
              "G": 5, "H": 11, "I": 15, "J": 10, "K": 11, "L": 8, "M": 1}),
    "hard": ("""
        aabccccdd
        aabbecfff
        gabhiiijj
        kkblimmmj
        kknlopppp
        qkrlosstt
        qrruvsswt
        qxyyvvswz
        xxxyyywwz
        """, {"a": 30, "b": 24, "c": 35, "d": 3, "e": 9, "f": 15, "g": 1, "h": 3,
              "i": 17, "j": 16, "k": 20, "l": 24, "m": 7, "n": 6, "o": 7, "p": 20,
              "q": 18, "r": 10, "s": 27, "t": 15, "u": 5, "v": 13, "w": 19, "x": 20,
              "y": 27, "z": 14}),
}

ROWS = [[9 * r + c for c in range(9)] for r in range(9)]
COLS = [[9 * r + c for r in range(9)] for c in range(9)]
BOXES = [[9 * (br + r) + bc + c for r in range(3) for c in range(3)]
         for br in (0, 3, 6) for bc in (0, 3, 6)]
UNITS = ROWS + COLS + BOXES
PEERS = [sorted({p for unit in UNITS if cell in unit for p in unit} - {cell}) for cell in range(81)]


class Contradiction(Exception):
    pass


class KillerSudoku:
    def __init__(self, layout, sums):
        letters = [ch for ch in layout if not ch.isspace()]
        if len(letters) != 81:
            raise ValueError("the cage layout needs exactly 81 letters")
        self.letters = letters
        self.cages = []  # (cells, sum)
        for letter in dict.fromkeys(letters):
            self.cages.append(([i for i, ch in enumerate(letters) if ch == letter], sums[letter]))
        self.cage_of = [None] * 81
        for k, (cells, _) in enumerate(self.cages):
            for c in cells:
                self.cage_of[c] = k
        # every set of distinct digits a cage may use: sum and size have to match
        self.combos = [[set(combo) for combo in combinations(range(1, 10), len(cells))
                        if sum(combo) == total] for cells, total in self.cages]
        # all-different units: rows, columns, boxes and the cages
        self.units = UNITS + [cells for cells, _ in self.cages]
        self.peers = [set(PEERS[c]) | set(self.cages[self.cage_of[c]][0]) - {c} for c in range(81)]
        self.nodes = 0

    # --- constraint propagation ----------------------------------------------------
    def propagate(self, domains):
        """Reduce the domains in place until nothing changes. Raises Contradiction."""
        changed = True
        while changed:
            changed = False
            # forward checking: an assigned value disappears from the peers
            for cell in range(81):
                if len(domains[cell]) == 1:
                    v = next(iter(domains[cell]))
                    for p in self.peers[cell]:
                        if v in domains[p]:
                            domains[p] = domains[p] - {v}
                            if not domains[p]:
                                raise Contradiction
                            changed = True
            # hidden single: a value possible in only one cell of a unit
            for unit in self.units[:27]:
                for v in range(1, 10):
                    places = [c for c in unit if v in domains[c]]
                    if not places:
                        raise Contradiction
                    if len(places) == 1 and len(domains[places[0]]) > 1:
                        domains[places[0]] = {v}
                        changed = True
            # cage sums (generalized arc consistency)
            for k, (cells, _) in enumerate(self.cages):
                support = [set() for _ in cells]
                for combo in self.combos[k]:
                    if self.fits(combo, [domains[c] for c in cells]):
                        for i, c in enumerate(cells):
                            support[i] |= domains[c] & combo
                for i, c in enumerate(cells):
                    if not support[i]:
                        raise Contradiction
                    if support[i] != domains[c]:
                        # keep only the values that a full cage combination supports
                        domains[c] = {v for v in support[i]
                                      if self.supported(v, i, cells, k, domains)}
                        if not domains[c]:
                            raise Contradiction
                        changed = True

    @staticmethod
    def fits(combo, doms):
        """Can the cells (with these domains) take exactly the digits of combo, one each?"""
        def place(i, left):
            if i == len(doms):
                return True
            return any(place(i + 1, left - {v}) for v in doms[i] & left)
        return place(0, combo)

    def supported(self, v, i, cells, k, domains):
        doms = [domains[c] for c in cells]
        doms[i] = {v}
        return any(v in combo and self.fits(combo, doms) for combo in self.combos[k])

    # --- backtracking search -------------------------------------------------------
    def solve(self, count_limit=1):
        """Backtracking with MRV and propagation. Returns the list of solutions found
        (stops after count_limit; use 2 to check that the solution is unique)."""
        self.nodes = 0
        solutions = []
        domains = [set(range(1, 10)) for _ in range(81)]
        try:
            self.propagate(domains)
        except Contradiction:
            return solutions
        self.backtrack(domains, solutions, count_limit)
        return solutions

    def backtrack(self, domains, solutions, count_limit):
        self.nodes += 1
        open_cells = [c for c in range(81) if len(domains[c]) > 1]
        if not open_cells:
            solutions.append([next(iter(d)) for d in domains])
            return
        cell = min(open_cells, key=lambda c: len(domains[c]))  # MRV
        for v in sorted(domains[cell]):
            child = [set(d) for d in domains]
            child[cell] = {v}
            try:
                self.propagate(child)
            except Contradiction:
                continue
            self.backtrack(child, solutions, count_limit)
            if len(solutions) >= count_limit:
                return

    # --- objective / output --------------------------------------------------------
    def objective(self, grid):
        bad = 0
        for unit in self.units:
            values = [grid[c] for c in unit]
            bad += sum(values.count(v) * (values.count(v) - 1) // 2 for v in set(values))
        bad += sum(1 for cells, total in self.cages if sum(grid[c] for c in cells) != total)
        return bad

    def print_cages(self):
        for r in range(9):
            if r and r % 3 == 0:
                print("------+-------+------")
            row = self.letters[9 * r:9 * r + 9]
            print(" | ".join(" ".join(row[i:i + 3]) for i in (0, 3, 6)))
        print("Sums:", ", ".join(f"{self.letters[cells[0]]}={total}" for cells, total in self.cages))


def print_grid(grid):
    for r in range(9):
        if r and r % 3 == 0:
            print("------+-------+------")
        row = [str(v) for v in grid[9 * r:9 * r + 9]]
        print(" | ".join(" ".join(row[i:i + 3]) for i in (0, 3, 6)))


def run(name, layout, sums):
    puzzle = KillerSudoku(layout, sums)
    total = sum(s for _, s in puzzle.cages)
    print(f"=== {name}: {len(puzzle.cages)} cages (sum of all cages {total}, must be 405) ===")
    puzzle.print_cages()
    print(f"Landscape: 9^81 = {sci(9 ** 81)} assignments")
    t = time.time()
    solutions = puzzle.solve(count_limit=2)
    elapsed = time.time() - t
    if not solutions:
        print(f"No solution ({puzzle.nodes} nodes, {elapsed:.2f}s)\n")
        return
    unique = "unique" if len(solutions) == 1 else "NOT unique"
    print(f"Backtracking + MRV + propagation: {puzzle.nodes} search nodes, {elapsed:.2f}s, "
          f"solution {unique}")
    print_grid(solutions[0])
    print(f"Objective f = {puzzle.objective(solutions[0])}\n")


def main():
    parser = argparse.ArgumentParser(description="Killer Sudoku as a CSP")
    parser.add_argument("level", nargs="?", choices=list(PUZZLES), help="omit to run all puzzles")
    args = parser.parse_args()
    for level in ([args.level] if args.level else PUZZLES):
        run(level, *PUZZLES[level])


if __name__ == "__main__":
    main()
