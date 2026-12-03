"""Torso Decompositions - hill climbing with random restarts on a small instance,
compared with the exact optimum (upper bound).

Problem (same as torso_decomposition.py, ESA SpOC 3)
-------
A solution is x = [p_1, ..., p_n, t]: a permutation of the vertices plus a threshold t.
The permutation orients the edges forward and adds fill-in edges; the torso is the last
n - t vertices (size = n - t), its width the largest out-degree of a torso vertex.
Objectives: maximize size, minimize width. Quality of a set of solutions: hypervolume.

Instance
--------
A random connected graph (random spanning tree + random extra edges), much smaller than
"easy" (n = 1357), so that the optimum can still be computed exactly. It is written to
data/torso/small.gr in the same edge-list format as the ESA graphs.

Hill climbing with random restarts
----------------------------------
Representation:  a permutation of the n vertices (t is not searched: one permutation gives
                 a point for every t, see front()).
Objective:       h(perm) = hypervolume of the front of the permutation (maximize).
Operator:        swap - exchange the vertices at two positions i < j.
                 Neighbourhood size: n(n-1)/2.
Step:            first improvement - the swaps are tried in random order and the first one
                 that increases h is taken. No swap increases h -> local optimum.
Random restarts: every restart begins from a new random permutation; the search stops
                 after a given number of restarts.
Archive:         every evaluated permutation adds its points; the answer is the best width
                 found for every torso size, over all restarts.

Output: the decision vectors of the hill climbing front and of the optimal front are saved
as JSON (ESA submission format) in results/torso_<instance>_hill_climbing.json and
results/torso_<instance>_optimum.json.

Upper bound (exact Pareto front by dynamic programming)
-----------
Fact (elimination game, Rose-Tarjan-Lueker 1976): after the fill-in, w is an out-neighbour
of v exactly when w comes after v and there is a path v ... w whose inner vertices all come
before v. So the out-degree of v depends only on the SET S of vertices before it:
    q(S, v) = number of vertices outside S + {v} reachable from v through S.
Let f(S) = the smallest possible width of the remaining vertices V - S (in the best order):
    f(V) = 0
    f(S) = min over v not in S of max( q(S, v), f(S + {v}) )
The order inside the prefix S does not matter for the torso, so
    best width for torso size s = min over |S| = n - s of f(S).
2^n subsets times n choices: fine for n <= 18. This front is optimal, so its hypervolume is
an upper bound for any algorithm; hill climbing reaches the optimum when it matches it.
"""
import argparse
import json
import os
import random
import re
import time

from torso_decomposition import front, hypervolume, out_degrees, read_graph, score, width_at, W_MAX


def generate_instance(n, extra, seed, path):
    """Random connected graph: a random spanning tree plus `extra` random edges."""
    rng = random.Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    edges = set()
    for i in range(1, n):
        u, v = order[i], order[rng.randrange(i)]          # connect to an earlier vertex
        edges.add((min(u, v), max(u, v)))
    while len(edges) < n - 1 + extra:
        u, v = rng.sample(range(n), 2)
        edges.add((min(u, v), max(u, v)))
    with open(path, "w") as f:
        for u, v in sorted(edges):
            f.write(f"{u} {v}\n")
    return read_graph(path)


# --- upper bound: exact front ------------------------------------------------------------
def exact_front(adj):
    """Exact best width for every torso size. Returns {size: (width, permutation)}."""
    n = len(adj)
    full = (1 << n) - 1
    nb = [sum(1 << w for w in adj[v]) for v in range(n)]

    def q(S, v):
        reach = nb[v]
        inside = reach & S                               # vertices of S reached so far
        seen = inside
        while inside:
            low = inside & -inside
            u = low.bit_length() - 1
            inside ^= low
            new = nb[u] & S & ~seen
            seen |= new
            inside |= new
            reach |= nb[u]
        return bin(reach & ~S & ~(1 << v)).count("1")

    f = {full: 0}
    choice = {}
    by_size = sorted(range(full), key=lambda S: -bin(S).count("1"))
    for S in by_size:                                    # bigger sets first
        best, best_v = None, None
        rest = full & ~S
        while rest:
            low = rest & -rest
            v = low.bit_length() - 1
            rest ^= low
            value = max(q(S, v), f[S | low])
            if best is None or value < best:
                best, best_v = value, v
        f[S], choice[S] = best, best_v

    result = {}
    for S in range(full):
        size = n - bin(S).count("1")
        if size not in result or f[S] < result[size][0]:
            result[size] = (f[S], S)
    fronts = {}
    for size, (width, S) in result.items():
        perm = [v for v in range(n) if S >> v & 1]       # prefix: any order
        T = S
        while T != full:                                 # torso: the optimal order
            v = choice[T]
            perm.append(v)
            T |= 1 << v
        fronts[size] = (width, perm)
    return fronts


def nondominated(points):
    """[(size, width)] -> only the points no other point dominates, size decreasing."""
    result = []
    for size, width in sorted(points, key=lambda p: (-p[0], p[1])):
        if not result or width < result[-1][1]:
            result.append((size, width))
    return result


# --- hill climbing -----------------------------------------------------------------------
class Archive:
    def __init__(self):
        self.best = {}  # size -> (width, permutation)

    def add(self, perm, points):
        for size, width in points:
            if size not in self.best or width < self.best[size][0]:
                self.best[size] = (width, list(perm))

    def points(self):
        return nondominated([(s, w) for s, (w, _) in self.best.items()])


def evaluate(adj, perm):
    points = front(out_degrees(adj, perm))
    return hypervolume(points, len(adj)), points


def hill_climb(adj, perm, rng, archive, stats):
    """First-improvement hill climbing with the swap operator. Returns (perm, value)."""
    n = len(adj)
    value, points = evaluate(adj, perm)
    archive.add(perm, points)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    improved = True
    while improved:
        improved = False
        rng.shuffle(pairs)
        for i, j in pairs:
            perm[i], perm[j] = perm[j], perm[i]          # apply the swap
            stats["evaluations"] += 1
            new_value, points = evaluate(adj, perm)
            archive.add(perm, points)
            if new_value > value:
                value = new_value
                stats["steps"] += 1
                improved = True
                break                                    # first improvement: take it
            perm[i], perm[j] = perm[j], perm[i]          # undo the swap
    return perm, value


def random_restarts(adj, restarts, seed, optimum=None, log=True):
    rng = random.Random(seed)
    n = len(adj)
    archive = Archive()
    stats = {"evaluations": 0, "steps": 0}
    best_value, reached_at = -1, None
    for r in range(1, restarts + 1):
        perm = list(range(n))
        rng.shuffle(perm)                                 # random restart
        start_value, _ = evaluate(adj, perm)
        perm, value = hill_climb(adj, perm, rng, archive, stats)
        best_value = max(best_value, value)
        archive_hv = hypervolume(archive.points(), n)
        if optimum is not None and reached_at is None and archive_hv >= optimum - 1e-12:
            reached_at = r
        if log:
            print(f"  restart {r:3}: start HV {start_value:.5f} -> local optimum {value:.5f}   "
                  f"archive HV {archive_hv:.5f}")
    return archive, stats, best_value, reached_at


def decision_vectors(adj, best):
    """{size: (width, perm)} -> ESA decision vectors [p_1, ..., p_n, t] for the nondominated
    points, each checked again with the evaluator."""
    n = len(adj)
    points = nondominated([(s, w) for s, (w, _) in best.items()])
    vectors = []
    for size, width in points:
        perm = best[size][1]
        x = list(perm) + [n - size]
        assert sorted(x[:-1]) == list(range(n))
        assert width_at(out_degrees(adj, x[:-1]), x[-1]) == width
        vectors.append({"size": size, "width": width, "x": x})
    return vectors


def save_json(path, instance, method, vectors, hv, problem=None):
    """ESA submission format plus a readable list of (size, width, x)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    data = [{"decisionVector": [v["x"] for v in vectors],
             "problem": problem or os.path.basename(instance),
             "challenge": "spoc-3-torso-decompositions",
             "method": method,
             "hypervolume": round(hv, 6),
             "score": score([(v["size"], v["width"]) for v in vectors], len(vectors[0]["x"]) - 1),
             "points": [{**v, "fitness": [v["width"], v["x"][-1]]} for v in vectors]}]
    text = json.dumps(data, indent=2)
    # one decision vector per line instead of one number per line
    text = re.sub(r"\[\s+([-\d,\s]+?)\s+\]", lambda m: "[" + ", ".join(m.group(1).split()).replace(",,", ",") + "]", text)
    with open(path, "w") as f:
        f.write(text + "\n")


def run(n, extra, seed, restarts, path, results="results"):
    adj = generate_instance(n, extra, seed, path)
    m = sum(len(a) for a in adj) // 2
    print(f"=== Instance {path}: n = {n}, m = {m} (seed {seed}) ===")
    degrees = sorted((len(a) for a in adj), reverse=True)
    print(f"Degrees: max {degrees[0]}, min {degrees[-1]}, average {2 * m / n:.1f}")

    t = time.time()
    exact = exact_front(adj)
    exact_points = nondominated([(s, w) for s, (w, _) in exact.items()])
    upper = hypervolume(exact_points, n)
    print(f"\nUpper bound (exact DP over 2^{n} = {2 ** n} subsets, {time.time() - t:.1f}s):")
    print(f"  optimal front: {exact_points}")
    print(f"  HV* = {upper:.5f}")
    for size, (width, perm) in exact.items():         # check every DP answer with the evaluator
        assert max(out_degrees(adj, perm)[n - size:]) == width

    print(f"\nHill climbing (swap, first improvement) with {restarts} random restarts:")
    t = time.time()
    archive, stats, best_single, reached_at = random_restarts(adj, restarts, seed, upper)
    elapsed = time.time() - t
    found = archive.points()
    hv = hypervolume(found, n)
    print(f"  {stats['evaluations']} evaluations, {stats['steps']} improving steps, {elapsed:.1f}s")
    print(f"  best single local optimum HV = {best_single:.5f}")
    print(f"  archive front: {found}")
    print(f"  archive HV = {hv:.5f}, ESA score = {score(found, n):,.0f}  (upper bound {upper:.5f}, gap {upper - hv:.5f}, "
          f"{100 * hv / upper:.2f}% of the optimum)")
    if reached_at:
        print(f"  optimum reached after {reached_at} restart(s)")
    else:
        print("  optimum NOT reached")

    hc_vectors = decision_vectors(adj, archive.best)
    opt_vectors = decision_vectors(adj, exact)
    name = os.path.splitext(os.path.basename(path))[0]
    hc_path = os.path.join(results, f"torso_{name}_hill_climbing.json")
    opt_path = os.path.join(results, f"torso_{name}_optimum.json")
    save_json(hc_path, path, f"hill climbing, swap, {restarts} random restarts, seed {seed}",
              hc_vectors, hv)
    save_json(opt_path, path, "exact dynamic programming (upper bound)", opt_vectors, upper)
    print(f"\n  Decision vectors x = [p_1, ..., p_n, t] of hill climbing (saved to {hc_path};")
    print(f"  the optimal ones to {opt_path}):")
    for v in hc_vectors:
        print(f"    size {v['size']:3}, width {v['width']:3}: {v['x']}")

    print("\n  size | optimal width | hill climbing")
    for size in range(n, 0, -1):
        opt = exact[size][0]
        # a torso of size s' >= s also gives one of size s with at most the same width
        hc = min((w for s, (w, _) in archive.best.items() if s >= size), default=W_MAX)
        mark = "" if hc == opt else "   <- worse"
        print(f"  {size:4} | {opt:13} | {hc:13}{mark}")
    print()


def main():
    parser = argparse.ArgumentParser(description="Torso decompositions: hill climbing vs exact optimum")
    parser.add_argument("-n", type=int, default=16, help="number of vertices (exact DP: n <= 18)")
    parser.add_argument("--extra", type=int, default=24, help="edges beyond the spanning tree")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--restarts", type=int, default=20)
    parser.add_argument("--out", default="data/torso/small.gr", help="where to write the instance")
    parser.add_argument("--results", default="results", help="folder for the JSON files")
    args = parser.parse_args()
    run(args.n, args.extra, args.seed, args.restarts, args.out, args.results)


if __name__ == "__main__":
    main()
