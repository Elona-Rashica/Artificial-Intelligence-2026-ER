"""Torso Decompositions - evolutionary algorithm: NSGA-II with OX crossover and swap mutation.

Problem (same as torso_decomposition.py, ESA SpOC 3)
-------
A solution is x = [p_1, ..., p_n, t]: a permutation of the vertices plus a threshold t.
The torso is the last n - t vertices (size = n - t); its width is the largest out-degree
of a torso vertex after the fill-in. Two objectives: maximize size, minimize width.

Representation
--------------
An individual is (permutation, t), i.e. exactly one decision vector, so it is one point
(size, width) in objective space. Both objectives are written as minimization:
    f1 = t           (small t  = big torso)
    f2 = width       (501 if any vertex has a degree above 500, as in the ESA evaluator)

NSGA-II (Deb et al., 2002)
-------
1. Population of N individuals: random permutations with random t
   (--init mixed: also the min-degree order with several thresholds).
2. Every generation:
   a. Parent selection: binary tournament - of two random individuals the one with the
      better (lower) Pareto rank wins; on equal rank the one with the bigger crowding
      distance (more isolated on the front) wins.
   b. Crossover (probability pc): OX, order crossover, on the permutations; the child
      takes t from one of the two parents.
   c. Mutation: swap two vertices (probability pm), and change t by a small random step
      (probability pt).
   d. Elitist replacement (mu + lambda): parents and children together (2N) are sorted
      into Pareto fronts (fast non-dominated sorting); the fronts fill the next
      population in order, and the last front that does not fit completely is cut by
      crowding distance (keep the most spread-out points).
3. Stop after a number of generations or a time limit.

OX crossover (Davis, 1985) keeps the result a valid permutation:
    copy a random segment p1[i:j] into the child at the same positions; then go through
    p2 starting at position j (wrapping around), skip the vertices already copied, and
    fill the free positions of the child starting at position j (wrapping around).
    p1 = 3 1 | 4 0 2 | 7 6 5        segment 4 0 2 (positions 2..4)
    p2 = 7 5 1 6 0 3 2 4            from position 5: 3 2 4 7 5 1 6 0 -> without 4 0 2:
                                    3 7 5 1 6
    child = 1 6 | 4 0 2 | 3 7 5      positions 5, 6, 7, 0, 1 get 3, 7, 5, 1, 6
    The child keeps a block of p1 in place and the relative order of the rest from p2.

Archive
-------
Every evaluated permutation gives a whole front (one point per t, see front()), so all
of them are added to an archive (best torso size per width). The answer is the archive
front, at most 20 decision vectors (greedy hypervolume choice), saved as JSON.
On small graphs (n <= 18) the exact optimal front (dynamic programming from
torso_hill_climbing.py) is computed as an upper bound.
"""
import argparse
import os
import random
import time

from torso_decomposition import (PROBLEMS, Archive, W_MAX, front, hypervolume, min_degree_order,
                                 out_degrees, read_graph, score, width_at)
from torso_hill_climbing import exact_front, nondominated, save_json


class Individual:
    __slots__ = ("perm", "t", "f", "rank", "crowd")

    def __init__(self, perm, t):
        self.perm = perm
        self.t = t
        self.f = None      # (t, width), both minimized
        self.rank = 0
        self.crowd = 0.0


# --- NSGA-II building blocks ---------------------------------------------------------------
def dominates(a, b):
    return a[0] <= b[0] and a[1] <= b[1] and a != b


def non_dominated_sort(pop):
    """Fast non-dominated sorting. Sets ind.rank (0 = first front); returns the fronts."""
    dominated_by = [[] for _ in pop]   # i dominates these
    count = [0] * len(pop)             # how many dominate i
    for i, p in enumerate(pop):
        for j in range(i + 1, len(pop)):
            q = pop[j]
            if dominates(p.f, q.f):
                dominated_by[i].append(j)
                count[j] += 1
            elif dominates(q.f, p.f):
                dominated_by[j].append(i)
                count[i] += 1
    fronts = [[i for i in range(len(pop)) if count[i] == 0]]
    while fronts[-1]:
        nxt = []
        for i in fronts[-1]:
            pop[i].rank = len(fronts) - 1
            for j in dominated_by[i]:
                count[j] -= 1
                if count[j] == 0:
                    nxt.append(j)
        fronts.append(nxt)
    return [[pop[i] for i in fr] for fr in fronts[:-1]]


def crowding_distance(front_inds):
    """Sum over both objectives of the normalized gap between the two neighbours."""
    for ind in front_inds:
        ind.crowd = 0.0
    if len(front_inds) <= 2:
        for ind in front_inds:
            ind.crowd = float("inf")
        return
    for k in range(2):
        front_inds.sort(key=lambda ind: ind.f[k])
        lo, hi = front_inds[0].f[k], front_inds[-1].f[k]
        front_inds[0].crowd = front_inds[-1].crowd = float("inf")
        if hi == lo:
            continue
        for i in range(1, len(front_inds) - 1):
            front_inds[i].crowd += (front_inds[i + 1].f[k] - front_inds[i - 1].f[k]) / (hi - lo)


def tournament(pop, rng):
    a, b = rng.sample(pop, 2)
    if a.rank != b.rank:
        return a if a.rank < b.rank else b
    return a if a.crowd >= b.crowd else b


def ox_crossover(p1, p2, rng):
    """Order crossover (OX): segment of p1 in place, the rest in the order of p2."""
    n = len(p1)
    i, j = sorted(rng.sample(range(n + 1), 2))
    child = [None] * n
    child[i:j] = p1[i:j]
    used = set(p1[i:j])
    fill = [p2[(j + k) % n] for k in range(n) if p2[(j + k) % n] not in used]
    for k, v in enumerate(fill):
        child[(j + k) % n] = v
    return child


def swap_mutation(perm, rng):
    i, j = rng.sample(range(len(perm)), 2)
    perm[i], perm[j] = perm[j], perm[i]


# --- the algorithm ------------------------------------------------------------------------
class NSGA2:
    def __init__(self, adj, pop_size, pc, pm, pt, rng):
        self.adj = adj
        self.n = len(adj)
        self.N = pop_size
        self.pc, self.pm, self.pt = pc, pm, pt
        self.rng = rng
        self.archive = Archive(self.n)
        self.evaluations = 0

    def evaluate(self, ind):
        degrees = out_degrees(self.adj, ind.perm)
        self.evaluations += 1
        self.archive.add(ind.perm, front(degrees))         # all thresholds of this order
        width = width_at(degrees, ind.t)
        ind.f = (ind.t, width)

    def initial_population(self, init):
        n, rng = self.n, self.rng
        pop = []
        if init == "mixed":
            greedy = min_degree_order(self.adj)
            for k in range(min(5, self.N)):                 # the greedy order at 5 thresholds
                pop.append(Individual(list(greedy), int(k * (n - 1) / 4)))
        while len(pop) < self.N:
            perm = list(range(n))
            rng.shuffle(perm)
            pop.append(Individual(perm, rng.randrange(n)))
        for ind in pop:
            self.evaluate(ind)
        self.select(pop)                                    # sets rank and crowding
        return pop

    def make_child(self, pop):
        rng, n = self.rng, self.n
        p1, p2 = tournament(pop, rng), tournament(pop, rng)
        if rng.random() < self.pc:
            perm = ox_crossover(p1.perm, p2.perm, rng)
        else:
            perm = list(p1.perm)
        t = rng.choice((p1.t, p2.t))
        if rng.random() < self.pm:
            swap_mutation(perm, rng)
        if rng.random() < self.pt:
            step = max(1, n // 20)
            t = min(n - 1, max(0, t + rng.randint(-step, step)))
        child = Individual(perm, t)
        self.evaluate(child)
        return child

    def select(self, pool):
        """(mu + lambda): best N of pool by rank, then by crowding distance."""
        nxt = []
        for fr in non_dominated_sort(pool):
            crowding_distance(fr)
            if len(nxt) + len(fr) <= self.N:
                nxt.extend(fr)
            else:
                fr.sort(key=lambda ind: -ind.crowd)
                nxt.extend(fr[:self.N - len(nxt)])
                break
        return nxt

    def run(self, generations, time_limit, init, log_every, upper=None):
        start = time.time()
        pop = self.initial_population(init)
        gen = 0
        while gen < generations and time.time() - start < time_limit:
            gen += 1
            children = [self.make_child(pop) for _ in range(self.N)]
            pop = self.select(pop + children)
            if log_every and (gen % log_every == 0 or gen == 1):
                hv = hypervolume([(s, w) for s, w, _ in self.archive.nondominated()], self.n)
                first = sorted({ind.f for ind in pop if ind.rank == 0})
                gap = f"   gap to optimum {upper - hv:.5f}" if upper is not None else ""
                print(f"  gen {gen:4}: {self.evaluations:6} evaluations, "
                      f"{len(first):3} points on the first front, archive HV {hv:.5f}{gap}")
        return pop, gen, time.time() - start


# --- reporting ----------------------------------------------------------------------------
def run(path, pop_size, generations, time_limit, seed, init, pc, pm, pt, results, log_every):
    adj = read_graph(path)
    n = len(adj)
    m = sum(len(a) for a in adj) // 2
    print(f"=== {path}: n = {n}, m = {m} ===")
    print(f"NSGA-II: population {pop_size}, OX crossover p = {pc}, swap mutation p = {pm}, "
          f"t mutation p = {pt}, init = {init}, seed {seed}")

    upper, exact = None, None
    if n <= 18:
        exact = exact_front(adj)
        exact_points = nondominated([(s, w) for s, (w, _) in exact.items()])
        upper = hypervolume(exact_points, n)
        print(f"Upper bound (exact DP): front {exact_points}, HV* = {upper:.5f}")

    algo = NSGA2(adj, pop_size, pc, pm, pt, random.Random(seed))
    pop, gens, elapsed = algo.run(generations, time_limit, init, log_every, upper)

    first = sorted({ind.f for ind in pop if ind.rank == 0})
    pop_points = nondominated([(n - t, w) for t, w in first])
    found = [(s, w) for s, w, _ in algo.archive.nondominated()]
    hv = hypervolume(found, n)
    print(f"\n{gens} generations, {algo.evaluations} evaluations, {elapsed:.1f}s")
    print(f"  final population, first front (size, width): {pop_points}")
    print(f"  final population HV = {hypervolume(pop_points, n):.5f}")
    print(f"  archive front: {sorted(found, reverse=True)[:25]}{' ...' if len(found) > 25 else ''}")
    print(f"  archive HV = {hv:.5f}, ESA score = {score(found, n):,.0f}")
    if upper is not None:
        reached = "optimum reached" if hv >= upper - 1e-12 else "optimum NOT reached"
        print(f"  upper bound {upper:.5f}, gap {upper - hv:.5f} "
              f"({100 * hv / upper:.2f}% of the optimum): {reached}")
        print("\n  size | optimal width | NSGA-II")
        for size in range(n, 0, -1):
            best = min((w for s, w in found if s >= size), default=W_MAX)
            mark = "" if best == exact[size][0] else "   <- worse"
            print(f"  {size:4} | {exact[size][0]:13} | {best:7}{mark}")

    # at most 20 decision vectors, each checked again from scratch
    vectors = []
    for size, width, perm in algo.archive.select(20):
        x = list(perm) + [n - size]
        assert sorted(x[:-1]) == list(range(n))
        assert width_at(out_degrees(adj, x[:-1]), x[-1]) == width
        vectors.append({"size": size, "width": width, "x": x})
    chosen_hv = hypervolume([(v["size"], v["width"]) for v in vectors], n)
    name = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(results, f"torso_{name}_nsga2.json")
    save_json(out, path, f"NSGA-II, population {pop_size}, {gens} generations, "
              f"{algo.evaluations} evaluations, OX + swap, init {init}, seed {seed}",
              vectors, chosen_hv, problem=PROBLEMS.get(name))   # ESA id for easy/medium/hard
    print(f"\n  {len(vectors)} decision vectors (HV {chosen_hv:.5f}, ESA score {score([(v['size'], v['width']) for v in vectors], n):,.0f}) saved to {out}\n")


def main():
    parser = argparse.ArgumentParser(description="Torso decompositions with NSGA-II (OX + swap)")
    parser.add_argument("graph", nargs="?", default="data/torso/small.gr",
                        help="edge list, e.g. data/torso/small.gr or data/torso/easy.gr")
    parser.add_argument("--pop", type=int, default=50, help="population size N")
    parser.add_argument("--generations", type=int, default=100)
    parser.add_argument("--time", type=float, default=float("inf"), help="time limit in seconds")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--init", choices=["random", "mixed"], default="random",
                        help="mixed = also the min-degree order in the first population")
    parser.add_argument("--pc", type=float, default=0.9, help="crossover probability")
    parser.add_argument("--pm", type=float, default=0.5, help="swap mutation probability")
    parser.add_argument("--pt", type=float, default=0.3, help="probability to change t")
    parser.add_argument("--results", default="results")
    parser.add_argument("--log-every", type=int, default=10)
    args = parser.parse_args()
    run(args.graph, args.pop, args.generations, args.time, args.seed, args.init,
        args.pc, args.pm, args.pt, args.results, args.log_every)


if __name__ == "__main__":
    main()
