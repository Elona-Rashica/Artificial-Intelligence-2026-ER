"""Torso Decompositions (ESA SpOC 3) - metaheuristics: local search / simulated annealing.

Problem (https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About,
         https://github.com/esa/SpOC3)
-------
Input: a connected undirected graph G with vertices 0..n-1 (edge list, data/torso/*.gr).
A solution is a decision vector x = [p_1, ..., p_n, t]: a permutation of the vertices and
a threshold t in {0, ..., n-1}.
    - The permutation orients every edge {u, v} from the earlier to the later vertex.
    - Scan the permutation from left to right; when a vertex u has two out-neighbours v, w
      that are not adjacent, add the edge {v, w} (fill-in edge, also oriented forward).
    - The torso is the last n - t vertices of the permutation: size = n - t.
    - width = the largest out-degree (with the fill-in edges) of a vertex in the torso.
Two objectives: maximize the size (small t) and minimize the width. The answer is a set
of at most 20 decision vectors approximating the Pareto front, scored by hypervolume.
ESA evaluator rule: if ANY vertex of the permutation (also before t) gets a degree above 500,
the evaluation stops and the vector gets width 501 (see width_at).

Representation:
    a permutation of the n vertices + the threshold t.
    For one permutation every t gives a point, so a single evaluation gives a whole front:
        width(t) = max out-degree over the positions t, t+1, ..., n-1   (a suffix maximum)
Evaluation (elimination game, O(n + fill)):
    higher[u] = out-neighbours of u. For u in permutation order: outdeg(u) = |higher[u]|;
    let v be the earliest out-neighbour of u, then higher[v] |= higher[u] - {v}.
    (Passing the clique on to v is enough: v will in turn pass it on, which gives the same
    filled graph as adding all the edges among the out-neighbours of u at once.)

Objective function:
    ESA score (official evaluator, see score()): fitness of one vector = [width, t], both
    minimized; score of the answer = -hypervolume of these points with reference point (n, n):
        score = -sum over the points (sorted by size) of (size_i - size_{i+1}) * (n - width_i)
    Lower (more negative) is better; easy: about -1.8 million.
    Internal measure (hypervolume()): the same area with reference width 501, divided by
    n * 501 so that it is in [0, 1]. Higher is better.
    Two objectives are turned into one with the epsilon-constraint method: for a target
    width w, a single local search maximizes
        f_w(perm) = largest torso size n - t with width(t) <= w.

Landscape (size of the search space):
    n! permutations times n thresholds: n! * n  (easy: 1357! * 1357 ~ 10^3667).

Algorithms:
    1. random permutation                      (baseline)
    2. greedy construction: minimum-degree elimination order - repeatedly eliminate the
       vertex of smallest degree in the current (filled) graph, it causes little fill-in.
    3. simulated annealing (local search), once for each of up to 19 target widths w:
         start:         the best permutation found so far for width <= w (at first: 2.)
         neighbourhood: move the "bad" vertex (the last one with out-degree > w) to a
                        random earlier position (60%), move a random vertex earlier (20%),
                        swap two random vertices (20%)
         acceptance:    not worse -> always; worse by d -> with probability exp(-d / T)
         cooling:       T goes geometrically from 3 to 0.05 (in vertices) over the run
       Every evaluated permutation feeds an archive: for every width the largest torso
       size found and its permutation. The final answer is the 20 archive points that give
       the largest hypervolume (greedy choice), checked again from scratch.
    (A first version ran simulated annealing directly on the hypervolume of one
    permutation; almost every move left it unchanged, so it hardly improved anything.)
"""
import argparse
import heapq
import json
import math
import random
import time

W_MAX = 501  # widths above 500 are scored as 501
MAX_TW = 500  # ESA evaluator: if ANY vertex of the permutation (also before t) gets a degree
              # above 500, the evaluation stops and the vector gets width 501


def width_at(degrees, t):
    """Width of the torso from position t, exactly as the ESA evaluator scores it."""
    if max(degrees) > MAX_TW:
        return W_MAX
    return max(degrees[t:])


def read_graph(path):
    edges = []
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2 and not line.startswith(("c", "p", "#")):
                edges.append((int(parts[0]), int(parts[1])))
    n = 1 + max(max(e) for e in edges)
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    return adj


def out_degrees(adj, perm):
    """Out-degree (with fill-in) of the vertex at every position of the permutation."""
    pos = [0] * len(perm)
    for i, v in enumerate(perm):
        pos[v] = i
    higher = [{w for w in adj[v] if pos[w] > pos[v]} for v in range(len(perm))]
    degrees = []
    for u in perm:
        h = higher[u]
        degrees.append(len(h))
        if len(h) > 1:
            v = min(h, key=pos.__getitem__)
            hv = higher[v]
            hv |= h
            hv.discard(v)
        higher[u] = None  # free memory, u is done
    return degrees


def front(degrees):
    """Pareto front of one permutation: [(size, width)], size decreasing, width decreasing."""
    n = len(degrees)
    if max(degrees) > MAX_TW:                # ESA: the whole permutation is invalid
        return [(n, W_MAX)]
    points = []
    best = -1
    for t in range(n - 1, -1, -1):          # suffix maximum from the end
        best = max(best, degrees[t])
        size, width = n - t, min(best, W_MAX)
        if points and points[-1][1] == width:
            points[-1] = (size, width)       # same width with a bigger torso dominates
        else:
            points.append((size, width))
    return points[::-1]


def hypervolume(points, n):
    """Normalized hypervolume of (size, width) points: the area of all (size', width')
    with 0 < size' <= size and width <= width' < 501 for some point, divided by n * 501."""
    area, width = 0, W_MAX
    pts = sorted(points, reverse=True)       # size decreasing
    for i, (size, w) in enumerate(pts):
        width = min(width, w)                # best width of any point at least this big
        next_size = pts[i + 1][0] if i + 1 < len(pts) else 0
        area += (size - next_size) * (W_MAX - width)
    return area / (n * W_MAX)


# --- the pygmo / ESA sign convention -------------------------------------------------------
# pygmo minimizes every objective, so "maximize size" is written as "minimize -size" and a
# quality that should be maximized (the hypervolume) is reported with a minus sign.
def fitness(adj, x):
    """Fitness of one decision vector x = [p_1, ..., p_n, t] as in the ESA evaluator (UDP):
    [width, t], both minimized (width 501 if any vertex has a degree above 500)."""
    perm, t = x[:-1], x[-1]
    return [width_at(out_degrees(adj, perm), t), t]


def esa_area(points, n):
    """Hypervolume of (size, width) points as the ESA evaluator computes it: fitness (width, t)
    with t = n - size, reference point (n, n), not normalized."""
    area, width = 0, n
    pts = sorted(points, reverse=True)
    for i, (size, w) in enumerate(pts):
        width = min(width, w)
        next_size = pts[i + 1][0] if i + 1 < len(pts) else 0
        area += (size - next_size) * (n - width)
    return area


def score(points, n):
    """The ESA leaderboard score of a set of (size, width) points: -hypervolume with reference
    point (n, n). Lower (more negative) is better; easy: about -1.8 million."""
    return -esa_area(points, n)


def min_degree_order(adj):
    """Greedy: always eliminate a vertex of minimum degree in the current elimination graph."""
    g = [set(a) for a in adj]
    heap = [(len(g[v]), v) for v in range(len(g))]
    heapq.heapify(heap)
    done = [False] * len(g)
    order = []
    while heap:
        d, v = heapq.heappop(heap)
        if done[v] or d != len(g[v]):
            continue  # outdated heap entry
        done[v] = True
        order.append(v)
        nbrs = g[v]
        for a in nbrs:                       # the neighbours of v become a clique
            g[a] |= nbrs
            g[a].discard(a)
            g[a].discard(v)
            heapq.heappush(heap, (len(g[a]), a))
        g[v] = set()
    return order


class Archive:
    """For every width the largest torso size seen, with the permutation that gives it."""

    def __init__(self, n):
        self.n = n
        self.best = {}  # width -> (size, perm)

    def add(self, perm, points):
        """Store perm for every width where it gives a bigger torso. Copies perm only once."""
        stored = None
        for size, width in points:
            if width not in self.best or size > self.best[width][0]:
                stored = stored or list(perm)
                self.best[width] = (size, stored)

    def nondominated(self):
        result = []
        for width in sorted(self.best):
            size, perm = self.best[width]
            if not result or size > result[-1][0]:
                result.append((size, width, perm))
        return result

    def select(self, k=20):
        """Greedy: pick k points one by one, each time the one that adds most to the ESA score."""
        candidates = self.nondominated()
        chosen = []
        while candidates and len(chosen) < k:
            best = max(candidates, key=lambda c: esa_area(
                [(s, w) for s, w, _ in chosen + [c]], self.n))
            chosen.append(best)
            candidates.remove(best)
        return sorted(chosen, key=lambda c: -c[0])


def torso_size(degrees, w):
    """f_w(perm): the largest torso size with width <= w (0 if even the last vertex is too wide,
    or if the permutation is invalid for ESA because some vertex has a degree above 500)."""
    if max(degrees) > MAX_TW:
        return 0
    for i in range(len(degrees) - 1, -1, -1):
        if degrees[i] > w:
            return len(degrees) - 1 - i
    return len(degrees)


def simulated_annealing(adj, start, w, archive, time_limit, rng, t0=3.0, t_end=0.05):
    """Maximize f_w(perm) (torso size with width <= w) by simulated annealing."""
    n = len(adj)
    perm = list(start)
    degrees = out_degrees(adj, perm)
    current = best = torso_size(degrees, w)
    stats = {"iterations": 0, "accepted": 0}
    begin = time.time()
    while time.time() - begin < time_limit and best < n:
        temperature = t0 * (t_end / t0) ** ((time.time() - begin) / time_limit)
        stats["iterations"] += 1
        bad = n - 1 - current                   # last position whose out-degree is > w
        candidate = perm[:]
        r = rng.random()
        if r < 0.6:                             # move the bad vertex to an earlier position
            candidate.insert(rng.randint(0, bad), candidate.pop(bad))
        elif r < 0.8:                           # move a random vertex to an earlier position
            i = rng.randrange(n)
            candidate.insert(rng.randint(0, i), candidate.pop(i))
        else:                                   # swap two random vertices
            i, j = rng.randrange(n), rng.randrange(n)
            candidate[i], candidate[j] = candidate[j], candidate[i]
        cand_degrees = out_degrees(adj, candidate)
        value = torso_size(cand_degrees, w)
        archive.add(candidate, front(cand_degrees))
        if value >= current or rng.random() < math.exp((value - current) / temperature):
            perm, degrees, current = candidate, cand_degrees, value
            stats["accepted"] += 1
            best = max(best, value)
    return best, stats


def targets(points, k):
    """Up to k target widths spread over the front (always the smallest full-size width - 1)."""
    widths = sorted({w for _, w in points})
    full = points[0][1]                         # width of the whole permutation (size n)
    chosen = {max(full - 1, 0)}
    step = max(1, len(widths) / (k - 1))
    chosen |= {widths[int(i * step)] for i in range(k - 1) if int(i * step) < len(widths)}
    return sorted(w for w in chosen if w < full or w == 0)


def describe(name, adj, perm):
    degrees = out_degrees(adj, perm)
    points = front(degrees)
    print(f"{name:<28} width(t=0) = {width_at(degrees, 0):4}   front points = {len(points):4}   "
          f"HV = {hypervolume(points, len(adj)):.5f}")
    return points


def run(path, time_limit, seed, out=None, problem_id=None):
    t = time.time()
    adj = read_graph(path)
    n = len(adj)
    m = sum(len(a) for a in adj) // 2
    print(f"=== {path}: n = {n} vertices, m = {m} edges (read in {time.time() - t:.1f}s) ===")
    print(f"Landscape: n! * n = {n}! * {n} ~ 10^{math.lgamma(n + 1) / math.log(10) + math.log10(n):.0f}")
    archive = Archive(n)

    rng = random.Random(seed)
    random_perm = list(range(n))
    rng.shuffle(random_perm)
    t = time.time()
    archive.add(random_perm, describe("random permutation", adj, random_perm))
    print(f"  (one evaluation: {time.time() - t:.3f}s)")

    t = time.time()
    greedy = min_degree_order(adj)
    archive.add(greedy, describe(f"min-degree ({time.time() - t:.1f}s)", adj, greedy))

    widths = targets([(sz, w) for sz, w, _ in reversed(archive.nondominated())], 19)
    per_target = time_limit / len(widths)
    print(f"Simulated annealing, {len(widths)} target widths x {per_target:.1f}s "
          f"(maximize the torso size with width <= w):")
    for w in widths:
        # start from the archive permutation with the biggest torso for this width
        start = max(((sz, p) for width, (sz, p) in archive.best.items() if width <= w),
                    key=lambda c: c[0], default=(0, greedy))[1]
        before = max((sz for width, (sz, _) in archive.best.items() if width <= w), default=0)
        best, stats = simulated_annealing(adj, start, w, archive, per_target, rng)
        print(f"  w <= {w:3}: torso size {before:5} -> {best:5}  "
              f"({stats['iterations']} iterations, {stats['accepted']} accepted)")
    print("Front from min-degree HV = "
          f"{hypervolume(front(out_degrees(adj, greedy)), n):.5f}, archive HV = "
          f"{hypervolume([(sz, w) for sz, w, _ in archive.nondominated()], n):.5f}")

    chosen = archive.select(20)
    hv = hypervolume([(s, w) for s, w, _ in chosen], n)
    print(f"Final answer: {len(chosen)} decision vectors, HV = {hv:.5f}, "
          f"ESA score = {score([(s, w) for s, w, _ in chosen], n):,.0f}")
    print("  (size, width): " + "  ".join(f"({s}, {w})" for s, w, _ in chosen))

    # check every chosen vector again from scratch
    vectors = []
    for size, width, perm in chosen:
        x = list(perm) + [n - size]
        degrees = out_degrees(adj, x[:-1])
        assert sorted(x[:-1]) == list(range(n)) and width_at(degrees, x[-1]) == width
        vectors.append(x)
    if out:
        submission = [{"decisionVector": vectors, "problem": problem_id,
                       "challenge": "spoc-3-torso-decompositions"}]
        with open(out, "w") as f:
            json.dump(submission, f)
        print(f"Submission written to {out}")
    print()


PROBLEMS = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}


def main():
    parser = argparse.ArgumentParser(description="Torso decompositions with simulated annealing")
    parser.add_argument("level", nargs="?", choices=list(PROBLEMS), default="easy")
    parser.add_argument("--file", help="another graph (edge list)")
    parser.add_argument("--time", type=float, default=30, help="seconds of simulated annealing")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", help="write an ESA submission JSON file")
    args = parser.parse_args()
    path = args.file or f"data/torso/{args.level}.gr"
    run(path, args.time, args.seed, args.out, PROBLEMS[args.level])


if __name__ == "__main__":
    main()
