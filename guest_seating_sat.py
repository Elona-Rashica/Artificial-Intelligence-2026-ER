"""SAT Problem - seating 100 guests at 10 tables (CNF formula + a DPLL solver).

Model
-----
G = 100 guests, T = 10 tables, C = 10 chairs per table. Given:
    Apart    - pairs (a, b) of guests that must NOT sit at the same table,
    Together - pairs (a, b) of guests that MUST sit at the same table,
    the gender of every guest (Men = set of men, Women = set of women).
At every table the difference between men and women is at most D = 3.

Boolean variables:
    x[g, t] = true  <=>  guest g sits at table t        (G * T = 1000 variables)

SAT formula (conjunction of the clauses below, i.e. CNF):
    (1) every guest sits at some table:
            for every g:              x[g,1] v x[g,2] v ... v x[g,T]
    (2) no guest sits at two tables:
            for every g, t1 < t2:     -x[g,t1] v -x[g,t2]
    (3) at most C guests per table:
            for every t:              AtMost_C( x[1,t], ..., x[G,t] )
        (since G = T * C, (1)-(3) together force exactly C guests at every table)
    (4) guests that must be apart:
            for every (a, b) in Apart, every t:      -x[a,t] v -x[b,t]
    (5) guests that must be together (x[a,t] <-> x[b,t]):
            for every (a, b) in Together, every t:   (-x[a,t] v x[b,t]) ^ (x[a,t] v -x[b,t])
    (6) gender balance |M_t - W_t| <= D, where M_t + W_t = C:
            |2 M_t - C| <= D   <=>   M_t <= (C + D) / 2  and  W_t <= (C + D) / 2
        so with C = 10, D = 3 every table has at most 6 men and at most 6 women
        (= 4, 5 or 6 men):
            for every t:   AtMost_6( x[m,t] : m in Men ) ^ AtMost_6( x[w,t] : w in Women )
    (7) symmetry breaking (tables are interchangeable, optional):  x[1,1]

AtMost_k(y_1..y_n) in CNF - sequential counter (Sinz, 2005), with helper variables
s[i,j] = "at least j of y_1..y_i are true" (j = 1..k):
        -y_1 v s[1,1]
        -s[1,j]                                   for j = 2..k
        -y_i v s[i,1]                             for i = 2..n
        -s[i-1,j] v s[i,j]                        for i = 2..n, j = 1..k
        -y_i v -s[i-1,j-1] v s[i,j]               for i = 2..n, j = 2..k
        -y_i v -s[i-1,k]                          for i = 2..n   (a (k+1)-th true y is forbidden)
    O(n * k) clauses instead of C(n, k+1) clauses for the direct encoding.

Landscape (size of the search space):
    all assignments of the x variables:              2^(G*T) = 2^1000
    every guest at one table (clauses (1),(2)):      T^G     = 10^100
    tables of exactly C guests (tables labelled):    G! / (C!)^T  ~ 2.4e92

Solver: DPLL (AIMA 7.6.1) with unit propagation (two watched literals) and backtracking.
Branching picks the guest with the fewest tables still possible (minimum remaining values)
and tries to seat them at one of those tables.
Objective function (to check a seating): number of violated conditions; 0 = solution.
"""
import argparse
import random
import time
from itertools import combinations
from math import factorial

from common import sci


class SeatingSAT:
    def __init__(self, guests, tables, chairs, genders, apart, together, max_diff=3):
        self.G, self.T, self.C = guests, tables, chairs
        self.genders = genders  # "M" or "F" for every guest
        self.apart = apart
        self.together = together
        self.D = max_diff
        self.n_vars = guests * tables
        self.clauses = []
        self.build()

    def x(self, g, t):
        """DIMACS number of the variable x[g, t] (guests and tables counted from 0)."""
        return g * self.T + t + 1

    def new_var(self):
        self.n_vars += 1
        return self.n_vars

    def at_most(self, ys, k):
        """Sequential counter encoding of AtMost_k(ys)."""
        n = len(ys)
        if k >= n:
            return
        if k == 0:
            self.clauses += [[-y] for y in ys]
            return
        s = [[self.new_var() for _ in range(k)] for _ in range(n - 1)]
        self.clauses.append([-ys[0], s[0][0]])
        for j in range(1, k):
            self.clauses.append([-s[0][j]])
        for i in range(1, n):
            if i < n - 1:
                self.clauses.append([-ys[i], s[i][0]])
                for j in range(k):
                    self.clauses.append([-s[i - 1][j], s[i][j]])
                for j in range(1, k):
                    self.clauses.append([-ys[i], -s[i - 1][j - 1], s[i][j]])
            self.clauses.append([-ys[i], -s[i - 1][k - 1]])

    def build(self):
        G, T, C, x = self.G, self.T, self.C, self.x
        for g in range(G):
            self.clauses.append([x(g, t) for t in range(T)])                      # (1)
            for t1, t2 in combinations(range(T), 2):
                self.clauses.append([-x(g, t1), -x(g, t2)])                       # (2)
        for t in range(T):
            self.at_most([x(g, t) for g in range(G)], C)                          # (3)
        for a, b in self.apart:
            for t in range(T):
                self.clauses.append([-x(a, t), -x(b, t)])                         # (4)
        for a, b in self.together:
            for t in range(T):
                self.clauses.append([-x(a, t), x(b, t)])                          # (5)
                self.clauses.append([x(a, t), -x(b, t)])
        limit = (C + self.D) // 2
        men = [g for g in range(G) if self.genders[g] == "M"]
        women = [g for g in range(G) if self.genders[g] == "F"]
        for t in range(T):
            self.at_most([x(g, t) for g in men], limit)                           # (6)
            self.at_most([x(g, t) for g in women], limit)
        self.clauses.append([x(0, 0)])                                            # (7)

    def to_dimacs(self):
        lines = [f"p cnf {self.n_vars} {len(self.clauses)}"]
        lines += [" ".join(map(str, c)) + " 0" for c in self.clauses]
        return "\n".join(lines) + "\n"

    # --- DPLL ----------------------------------------------------------------------
    def solve(self, max_backtracks=100_000, log=None):
        """DPLL with unit propagation. Returns (seating or None, stats);
        stats["limit"] is set when the search was stopped after max_backtracks.
        log(event, literal, forced, ok), if given, is called after every decision and
        backtrack (forced = the literals that unit propagation assigned after it)."""
        n = self.n_vars
        value = [0] * (n + 1)          # 0 unassigned, 1 true, -1 false
        watches = {}                   # literal -> clauses watching it
        clauses = [list(c) for c in self.clauses]
        trail, units = [], []
        stats = {"decisions": 0, "propagations": 0, "backtracks": 0}

        def val(lit):
            v = value[abs(lit)]
            return v if lit > 0 else -v

        for c in clauses:
            if len(c) == 1:
                units.append(c[0])
            else:
                for lit in c[:2]:
                    watches.setdefault(lit, []).append(c)

        def assign(lit):
            value[abs(lit)] = 1 if lit > 0 else -1
            trail.append(lit)

        def propagate(queue):
            """Assign the literals in queue and everything they force. False on conflict."""
            i = len(trail)
            for lit in queue:
                if val(lit) == -1:
                    return False
                if val(lit) == 0:
                    assign(lit)
            while i < len(trail):
                false_lit = -trail[i]
                i += 1
                watching = watches.get(false_lit, [])
                keep = []
                for k, c in enumerate(watching):
                    if c[0] == false_lit:          # keep the false watch in position 1
                        c[0], c[1] = c[1], c[0]
                    if val(c[0]) == 1:
                        keep.append(c)
                        continue
                    for j in range(2, len(c)):     # look for a new literal to watch
                        if val(c[j]) != -1:
                            c[1], c[j] = c[j], c[1]
                            watches.setdefault(c[1], []).append(c)
                            break
                    else:
                        keep.append(c)
                        if val(c[0]) == -1:        # every literal is false: conflict
                            keep.extend(watching[k + 1:])
                            watches[false_lit] = keep
                            return False
                        assign(c[0])               # unit clause
                        stats["propagations"] += 1
                watches[false_lit] = keep
            return True

        def choose():
            """MRV: the unseated guest with the fewest possible tables. Value ordering: the
            possible table with the fewest guests of that gender already seated there."""
            same = [[0] * self.T for _ in range(2)]     # [man?][table] = seated so far
            best = None
            for g in range(self.G):
                tables = [t for t in range(self.T) if value[self.x(g, t)] != -1]
                seated = [t for t in tables if value[self.x(g, t)] == 1]
                if seated:
                    same[self.genders[g] == "M"][seated[0]] += 1
                elif best is None or len(tables) < len(best[1]):
                    best = (g, tables)
            if best is not None:
                g, tables = best
                counts = same[self.genders[g] == "M"]
                return self.x(g, min(tables, key=lambda t: counts[t]))
            for v in range(1, n + 1):            # helper variables left: try false
                if value[v] == 0:
                    return -v
            return None

        if not propagate(units):
            return None, stats
        decisions = []                           # (trail length before, literal, flipped?)
        while True:
            lit = choose()
            if lit is None:
                return self.decode(value), stats
            stats["decisions"] += 1
            decisions.append((len(trail), lit, False))
            ok = propagate([lit])
            if log:
                log("decide", lit, trail[decisions[-1][0] + 1:], ok)
            while not ok:
                # backtrack to the last decision that has not been flipped yet
                while decisions and decisions[-1][2]:
                    decisions.pop()
                if not decisions:
                    return None, stats
                size, lit, _ = decisions.pop()
                for l in trail[size:]:
                    value[abs(l)] = 0
                del trail[size:]
                stats["backtracks"] += 1
                if stats["backtracks"] > max_backtracks:
                    stats["limit"] = True
                    return None, stats
                decisions.append((size, -lit, True))
                ok = propagate([-lit])
                if log:
                    log("backtrack", -lit, trail[size + 1:], ok)

    def decode(self, value):
        return [next(t for t in range(self.T) if value[self.x(g, t)] == 1) for g in range(self.G)]

    # --- objective -----------------------------------------------------------------
    def objective(self, seating):
        """Number of violated conditions (0 = valid seating)."""
        bad = sum(1 for a, b in self.apart if seating[a] == seating[b])
        bad += sum(1 for a, b in self.together if seating[a] != seating[b])
        for t in range(self.T):
            at = [g for g in range(self.G) if seating[g] == t]
            men = sum(1 for g in at if self.genders[g] == "M")
            bad += len(at) != self.C
            bad += abs(men - (len(at) - men)) > self.D
        return bad


def random_instance(seed, guests=100, apart_pairs=200, together_pairs=30):
    """Random instance: half men / half women, random 'apart' and 'together' pairs
    (a 'together' pair is never also an 'apart' pair, groups stay at most 4 guests)."""
    rng = random.Random(seed)
    genders = ["M"] * (guests // 2) + ["F"] * (guests - guests // 2)
    rng.shuffle(genders)
    group = list(range(guests))  # union-find of 'together' groups

    def find(g):
        while group[g] != g:
            g = group[g]
        return g

    together = []
    while len(together) < together_pairs:
        a, b = rng.sample(range(guests), 2)
        ra, rb = find(a), find(b)
        size = sum(1 for g in range(guests) if find(g) in (ra, rb))
        if ra != rb and size <= 4:
            group[ra] = rb
            together.append((a, b))
    apart = set()
    while len(apart) < apart_pairs:
        a, b = sorted(rng.sample(range(guests), 2))
        if find(a) != find(b):
            apart.add((a, b))
    return genders, sorted(apart), together


def run(seed, apart_pairs, together_pairs, dimacs=None, max_backtracks=100_000):
    G, T, C = 100, 10, 10
    genders, apart, together = random_instance(seed, G, apart_pairs, together_pairs)
    sat = SeatingSAT(G, T, C, genders, apart, together)
    print(f"=== {G} guests, {T} tables x {C} chairs, seed {seed} ===")
    print(f"{genders.count('M')} men, {genders.count('F')} women, "
          f"{len(apart)} 'apart' pairs, {len(together)} 'together' pairs")
    print(f"CNF: {sat.n_vars} variables ({G * T} x[g,t] + {sat.n_vars - G * T} counter helpers), "
          f"{len(sat.clauses)} clauses")
    print(f"Landscape: 2^{G * T} = {sci(2 ** (G * T))}, T^G = {sci(T ** G)}, "
          f"G!/(C!)^T = {sci(factorial(G) // factorial(C) ** T)}")
    if dimacs:
        with open(dimacs, "w") as f:
            f.write(sat.to_dimacs())
        print(f"Formula written to {dimacs} (DIMACS CNF)")

    t = time.time()
    seating, stats = sat.solve(max_backtracks)
    elapsed = time.time() - t
    print(f"DPLL: {stats['decisions']} decisions, {stats['backtracks']} backtracks, "
          f"{stats['propagations']} unit propagations, {elapsed:.2f}s")
    if stats.get("limit"):
        print(f"Stopped after {max_backtracks} backtracks without an answer.\n")
        return
    if seating is None:
        print("UNSATISFIABLE: no seating satisfies all conditions.\n")
        return
    for t in range(T):
        at = [g for g in range(G) if seating[g] == t]
        men = sum(1 for g in at if genders[g] == "M")
        names = " ".join(f"M{g + 1}" for g in at)
        print(f"Table {t + 1:2}: {men} men, {len(at) - men} women | {names}")
    print(f"Objective f = {sat.objective(seating)} (violated conditions)\n")


def main():
    parser = argparse.ArgumentParser(description="Seating 100 guests at 10 tables as a SAT problem")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--apart", type=int, default=200, help="number of 'apart' pairs")
    parser.add_argument("--together", type=int, default=30, help="number of 'together' pairs")
    parser.add_argument("--dimacs", help="also write the formula to this .cnf file")
    parser.add_argument("--max-backtracks", type=int, default=100_000)
    args = parser.parse_args()
    run(args.seed, args.apart, args.together, args.dimacs, args.max_backtracks)


if __name__ == "__main__":
    main()
